import time
import logging
from datetime import datetime
from core.storage import storage

logger = logging.getLogger(__name__)

class RaceTimer:
    def __init__(self):
        self.state = "IDLE"  # IDLE, READY, RUNNING, FINISHED
        self.start_time = None
        self.end_time = None
        self.penalties = 0  # in milliseconds
        self.dq = False  # Desclassificado
        
        self.current_competitor = None
        self._callbacks = []

        self._recover_state()

    def _recover_state(self):
        """Recovers state from storage on restart"""
        try:
            estado = storage.load("estado")
            if estado and estado.get("status") == "RUNNING":
                # System crashed while running!
                logger.warning("System restarted while a race was RUNNING. Marked as INTERRUPTED.")
                self.state = "INTERRUPTED"
                self.current_competitor = estado.get("current_competitor")
                # perf_counter value from before boot is meaningless; store ISO for logs only
                self.start_time = None  
                storage.append_log("FALHA", competidor=self.current_competitor, erros="Queda de energia durante a prova. Prova marcada como interrompida.")
            elif estado and estado.get("status") == "INTERRUPTED":
                # Recovered from a previous INTERRUPTED — keep it for operator decision
                self.state = "INTERRUPTED"
                self.current_competitor = estado.get("current_competitor")
                self.start_time = None
            else:
                recovered_state = estado.get("status", "IDLE")
                # Avoid restoring RUNNING on clean restart (should have been caught above)
                self.state = recovered_state if recovered_state not in ("RUNNING",) else "IDLE"
                self.current_competitor = estado.get("current_competitor")
        except Exception as e:
            logger.error(f"Failed to recover state: {e}")

    def _save_state(self):
        storage.save("estado", {
            "status": self.state,
            # perf_counter is relative to boot — store ISO timestamp for human logs
            "race_started_at": datetime.now().isoformat() if self.state == "RUNNING" else None,
            "current_competitor": self.current_competitor
        })

    def register_callback(self, callback):
        """Register a callback for state changes (e.g. to emit WebSockets)"""
        self._callbacks.append(callback)

    def _notify(self, event_type, data=None):
        for cb in self._callbacks:
            cb(event_type, data)

    def prepare(self, competitor_data):
        """Prepare for the race to start"""
        self.current_competitor = competitor_data
        self.state = "READY"
        self.start_time = None
        self.end_time = None
        self.penalties = 0
        self.dq = False
        self._save_state()
        storage.append_log("PREPARAR_PROVA", competidor=competitor_data.get("nome"))
        self._notify("state_change", {"state": self.state, "competitor": self.current_competitor})

    def trigger_sensor(self):
        """Called when the IR beam is broken"""
        now = time.perf_counter()
        
        if self.state == "READY":
            # First pass: Start
            self.start_time = now
            self.state = "RUNNING"
            self._save_state()
            storage.append_log("LARGADA", competidor=self.current_competitor.get("nome") if self.current_competitor else "Desconhecido")
            self._notify("state_change", {"state": self.state})
            
        elif self.state == "RUNNING":
            # Second pass: Finish
            self.end_time = now
            self.state = "FINISHED"
            self._save_state()
            self._finalize_race()

    def add_penalty(self, seconds):
        """Add time penalty"""
        if self.state in ["RUNNING", "FINISHED"]:
            self.penalties += (seconds * 1000)
            comp_nome = self.current_competitor.get("nome") if self.current_competitor else "Desconhecido"
            storage.append_log("PENALIDADE", competidor=comp_nome, erros=f"+{seconds}s")
            self._notify("penalty_update", {"penalties": self.penalties, "dq": self.dq})
            # Do NOT re-call _finalize_race here; result is already saved.
            # Penalty updates are reflected via penalty_update socket event.

    def set_dq(self, is_dq):
        """Set Disqualified status"""
        if self.state in ["RUNNING", "FINISHED"]:
            self.dq = is_dq
            comp_nome = self.current_competitor.get("nome") if self.current_competitor else "Desconhecido"
            storage.append_log("DQ", competidor=comp_nome, erros="Desclassificado")
            self._notify("penalty_update", {"penalties": self.penalties, "dq": self.dq})

    def _finalize_race(self):
        """Calculates final time and saves result"""
        bruto_ms = (self.end_time - self.start_time) * 1000 if self.start_time and self.end_time else 0
        final_ms = bruto_ms + self.penalties

        resultado = {
            "timestamp": time.time(),
            "competidor": self.current_competitor,
            "tempo_bruto_ms": bruto_ms,
            "penalidades_ms": self.penalties,
            "dq": self.dq,
            "tempo_final_ms": final_ms if not self.dq else 999999999 # Max value for sorting
        }

        # Save to resultados
        resultados = storage.load("resultados")
        resultados.append(resultado)
        storage.save("resultados", resultados)

        # Update ranking
        self._update_ranking(resultado)

        storage.append_log("FIM_PROVA", competidor=self.current_competitor.get("nome") if self.current_competitor else "Desconhecido")
        self._notify("race_finished", resultado)
        self.state = "IDLE"
        self._save_state()

    def _update_ranking(self, resultado):
        ranking = storage.load("ranking")
        ranking.append(resultado)
        # Sort by tempo_final_ms. DQs go to the bottom.
        ranking.sort(key=lambda x: x["tempo_final_ms"])
        storage.save("ranking", ranking)
        self._notify("ranking_update", ranking)

    def cancel(self):
        """Cancel current race"""
        # Read name BEFORE zeroing current_competitor to avoid NoneType error
        comp_nome = self.current_competitor.get("nome") if self.current_competitor else "Desconhecido"
        self.state = "IDLE"
        self.start_time = None
        self.end_time = None
        self.penalties = 0
        self.dq = False
        self.current_competitor = None
        self._save_state()
        storage.append_log("CANCELAR", competidor=comp_nome)
        self._notify("state_change", {"state": self.state, "competitor": None})

    def get_current_time(self):
        """Returns current time dict for real-time display"""
        if self.state == "RUNNING" and self.start_time:
            current_ms = (time.perf_counter() - self.start_time) * 1000
            return {
                "ms": current_ms,
                "penalties": self.penalties,
                "dq": self.dq,
                "total": current_ms + self.penalties
            }
        elif self.state == "FINISHED" and self.end_time and self.start_time:
            current_ms = (self.end_time - self.start_time) * 1000
            return {
                "ms": current_ms,
                "penalties": self.penalties,
                "dq": self.dq,
                "total": current_ms + self.penalties
            }
        return {"ms": 0, "penalties": self.penalties, "dq": self.dq, "total": 0}

timer_engine = RaceTimer()

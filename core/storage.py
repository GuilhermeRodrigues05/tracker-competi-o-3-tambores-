import json
import os
import logging
from datetime import datetime
from threading import Lock

logger = logging.getLogger(__name__)

class StorageManager:
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        
        # Files mapped by user request
        self.files = {
            "competidores": "competidores.json",
            "resultados": "resultados.json",
            "ranking": "ranking.json",
            "eventos": "eventos.json",
            "configuracoes": "configuracoes.json",
            "logs": "logs.json",
            "estado": "estado.json"
        }
        
        # Default empty states for each file type
        self.defaults = {
            "competidores": [],
            "resultados": [],
            "ranking": [],
            "eventos": {},
            "configuracoes": {"debounce_ms": 300},
            "logs": [],
            "estado": {"status": "IDLE", "current_competitor": None, "start_time": None}
        }

        self.locks = {key: Lock() for key in self.files.keys()}
        self._initialize_files()

    def _initialize_files(self):
        """Ensure all files exist and are valid JSON. If not, create them."""
        for key, filename in self.files.items():
            filepath = os.path.join(self.data_dir, filename)
            if not os.path.exists(filepath):
                self._save(key, self.defaults[key])
            else:
                try:
                    # Validate existing file
                    self._load(key)
                except json.JSONDecodeError:
                    logger.warning(f"File {filename} corrupted. Re-initializing.")
                    # Backup corrupted file if needed
                    os.rename(filepath, filepath + f".corrupt.{int(datetime.now().timestamp())}")
                    self._save(key, self.defaults[key])

    def _get_filepath(self, key):
        if key not in self.files:
            raise ValueError(f"Unknown storage key: {key}")
        return os.path.join(self.data_dir, self.files[key])

    def _load(self, key):
        filepath = self._get_filepath(key)
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _save(self, key, data):
        filepath = self._get_filepath(key)
        temp_filepath = filepath + ".tmp"
        # Atomic write: write to temp file, then rename
        with open(temp_filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temp_filepath, filepath)

    # Public thread-safe methods
    def load(self, key):
        with self.locks[key]:
            return self._load(key)

    def save(self, key, data):
        with self.locks[key]:
            self._save(key, data)

    def append_log(self, evento, competidor=None, operador="Sistema", erros=None):
        """Helper for structured logging"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "evento": evento,
            "competidor": competidor,
            "operador": operador,
            "erros": erros
        }
        with self.locks["logs"]:
            logs = self._load("logs")
            logs.append(log_entry)
            self._save("logs", logs)

storage = StorageManager()

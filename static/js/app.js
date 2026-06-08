const App = {
    socket: null,
    competidores: [],
    
    initSocket: function() {
        this.socket = io();
        
        this.socket.on('connect', () => {
            console.log('Connected to server');
        });

        this.socket.on('state_change', (data) => {
            this.updateStateUI(data);
        });

        this.socket.on('timer_update', (data) => {
            this.updateTimerUI(data);
        });

        this.socket.on('penalty_update', (data) => {
            this.updatePenaltyUI(data);
        });

        this.socket.on('race_finished', (data) => {
            // Flash timer or show specific alert
            this.fetchRanking();
        });

        this.socket.on('ranking_update', (data) => {
            this.renderRanking(data);
            this.renderTop3(data);
        });
    },

    formatTime: function(ms) {
        if (ms >= 999999999) return "DQ";
        let total_seconds = ms / 1000;
        let mins = Math.floor(total_seconds / 60);
        let secs = total_seconds % 60;
        return `${mins.toString().padStart(2, '0')}:${secs.toFixed(3).padStart(6, '0')}`;
    },

    // --- DASHBOARD METHODS ---
    initDashboard: function() {
        this.initSocket();
    },

    // --- OPERATOR METHODS ---
    initOperator: function() {
        this.initSocket();
        
        const form = document.getElementById('formCadastro');
        if(form) {
            form.addEventListener('submit', (e) => {
                e.preventDefault();
                this.cadastrarCompetidor();
            });
        }
    },

    switchTab: function(tab) {
        // Tab buttons
        document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
        const activeBtn = document.getElementById(`tab-${tab}`);
        if(activeBtn) activeBtn.classList.add('active');

        // Tab panels
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        const activePanel = document.getElementById(`panel-${tab}`);
        if(activePanel) activePanel.classList.add('active');
    },

    fetchCompetidores: async function() {
        const res = await fetch('/api/competidores');
        const data = await res.json();
        this.competidores = data;
        
        const select = document.getElementById('selectCompetidor');
        if(select) {
            select.innerHTML = '<option value="">Selecione...</option>';
            data.forEach(c => {
                const opt = document.createElement('option');
                opt.value = JSON.stringify(c);
                opt.textContent = `${c.nome} - ${c.cavalo} (${c.categoria})`;
                select.appendChild(opt);
            });
        }
    },

    cadastrarCompetidor: async function() {
        const payload = {
            nome: document.getElementById('cadNome').value,
            cavalo: document.getElementById('cadCavalo').value,
            categoria: document.getElementById('cadCategoria').value
        };

        const res = await fetch('/api/competidores', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });

        if(res.ok) {
            document.getElementById('formCadastro').reset();
            this.fetchCompetidores();
            alert('Competidor cadastrado com sucesso!');
        }
    },

    prepareRace: async function() {
        const select = document.getElementById('selectCompetidor');
        if(!select || !select.value) {
            alert('Selecione um competidor!');
            return;
        }

        const competitor = JSON.parse(select.value);
        await fetch('/api/preparar', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({competitor})
        });
    },

    cancelRace: async function() {
        await fetch('/api/cancelar', { method: 'POST' });
    },

    addPenalty: async function(seconds, dq=false) {
        await fetch('/api/penalidade', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({seconds, dq})
        });
    },

    triggerMockSensor: async function() {
        await fetch('/api/mock_sensor', { method: 'POST' });
    },

    // --- SHARED UI UPDATES ---
    fetchState: async function() {
        const res = await fetch('/api/estado');
        const data = await res.json();
        this.updateStateUI(data);
    },

    fetchRanking: async function() {
        const res = await fetch('/api/ranking');
        const data = await res.json();
        this.renderRanking(data);
        this.renderTop3(data);
    },

    updateStateUI: function(data) {
        if(!data) return;
        
        const state = data.state;
        const comp = data.competitor;

        const pillClass = {
            'IDLE':        'pill pill-idle',
            'READY':       'pill pill-ready',
            'RUNNING':     'pill pill-running',
            'FINISHED':    'pill pill-finished',
            'INTERRUPTED': 'pill pill-idle',
        };

        const pillLabel = {
            'IDLE':        'Aguardando',
            'READY':       'Aguardando Largada',
            'RUNNING':     'Prova em Andamento',
            'FINISHED':    'Finalizado',
            'INTERRUPTED': '⚠ Interrompido',
        };

        const timerClass = {
            'RUNNING':  'timer-value running',
            'FINISHED': 'timer-value finished',
        };

        const raceStatus = document.getElementById('raceStatus');
        const opStatus   = document.getElementById('opStatus');
        const mainTimer  = document.getElementById('mainTimer');

        if(raceStatus) {
            raceStatus.className = pillClass[state] || 'pill pill-idle';
            raceStatus.innerText = pillLabel[state] || state;
        }
        if(opStatus) {
            opStatus.className = pillClass[state] || 'pill pill-idle';
            opStatus.innerText = pillLabel[state] || state;
        }
        if(mainTimer && timerClass[state]) {
            mainTimer.className = timerClass[state];
        } else if(mainTimer) {
            mainTimer.className = 'timer-value';
        }

        const cName  = document.getElementById('compName');
        const cHorse = document.getElementById('compHorse');
        const cCat   = document.getElementById('compCategory');

        if(comp) {
            if(cName)  cName.innerText  = comp.nome;
            if(cHorse) cHorse.innerText = comp.cavalo;
            if(cCat)   cCat.innerText   = comp.categoria;
        } else {
            if(cName)  cName.innerText  = '—';
            if(cHorse) cHorse.innerText = '—';
            if(cCat)   cCat.innerText   = '—';
        }
        
        if(state === 'READY' || state === 'IDLE') {
             this.updatePenaltyUI({penalties: 0, dq: false});
        }
    },

    updateTimerUI: function(data) {
        const mainTimer = document.getElementById('mainTimer');
        const opTimer   = document.getElementById('opTimer');
        
        const formatted = this.formatTime(data.total);
        if(mainTimer) mainTimer.innerText = formatted;
        if(opTimer)   opTimer.innerText   = formatted;
        
        this.updatePenaltyUI(data);
    },

    updatePenaltyUI: function(data) {
        // Update both dashboard and operator penalty alerts
        ['penaltyAlert', 'opPenaltyAlert'].forEach(id => {
            const el = document.getElementById(id);
            if(!el) return;

            if(data.dq) {
                el.innerText = 'DESCLASSIFICADO';
                el.style.color = 'var(--danger)';
                el.classList.remove('d-none');
                el.classList.add('visible');
            } else if(data.penalties > 0) {
                const secs = data.penalties / 1000;
                el.innerText = `+ ${secs}s penalidade`;
                el.style.color = 'var(--gold)';
                el.classList.remove('d-none');
                el.classList.add('visible');
            } else {
                el.classList.add('d-none');
                el.classList.remove('visible');
            }
        });
    },

    // --- RANKING METHODS ---
    initRanking: function() {
        this.initSocket();
    },

    renderRanking: function(data) {
        const tbody = document.querySelector('#rankingTable tbody');
        if(!tbody) return;

        tbody.innerHTML = '';

        if(!data || data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; color: var(--text-muted); padding: 2rem;">Nenhum resultado ainda.</td></tr>';
            return;
        }

        data.forEach((row, index) => {
            const tr = document.createElement('tr');
            
            const posClass = index === 0 ? 'td-pos gold' : index === 1 ? 'td-pos silver' : index === 2 ? 'td-pos bronze' : 'td-pos';
            let penText = row.penalidades_ms > 0 ? `+${row.penalidades_ms/1000}s` : '—';
            const penColor = row.dq ? 'var(--danger)' : row.penalidades_ms > 0 ? 'var(--gold)' : 'var(--text-muted)';
            if(row.dq) penText = 'DQ';
            
            tr.innerHTML = `
                <td class="${posClass}">${index + 1}</td>
                <td>${row.competidor.nome}</td>
                <td style="color: var(--text-muted);">${row.competidor.cavalo}</td>
                <td style="color: var(--text-muted); font-size: 0.85rem;">${row.competidor.categoria}</td>
                <td class="td-time" style="color: var(--text-muted);">${this.formatTime(row.tempo_bruto_ms)}</td>
                <td style="color: ${penColor}; font-weight: 600;">${penText}</td>
                <td class="td-time">${this.formatTime(row.tempo_final_ms)}</td>
            `;
            tbody.appendChild(tr);
        });
    },

    renderTop3: function(data) {
        for(let i = 0; i < 3; i++) {
            const rank     = i + 1;
            const nameEl   = document.getElementById(`rank${rank}Name`);
            const timeEl   = document.getElementById(`rank${rank}Time`);
            
            if(nameEl && timeEl) {
                if(data[i]) {
                    nameEl.innerText = `${data[i].competidor.nome} — ${data[i].competidor.cavalo}`;
                    timeEl.innerText = this.formatTime(data[i].tempo_final_ms);
                } else {
                    nameEl.innerText = '—';
                    timeEl.innerText = '—';
                }
            }
        }
    }
};

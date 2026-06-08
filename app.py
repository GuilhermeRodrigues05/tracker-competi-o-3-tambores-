from flask import Flask, render_template, request, jsonify, send_file
from flask_socketio import SocketIO
import threading
import time

from core.storage import storage
from core.timer import timer_engine
from core.hardware import SensorHandler
from core.export import exporter

app = Flask(__name__)
app.config['SECRET_KEY'] = 'tres_tambores_secret'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Connect Timer to SocketIO
def on_state_change(event_type, data):
    socketio.emit(event_type, data)
timer_engine.register_callback(on_state_change)

# Initialize Sensor
def handle_sensor_trigger():
    timer_engine.trigger_sensor()

configuracoes = storage.load("configuracoes")
debounce_ms = configuracoes.get("debounce_ms", 300)
sensor = SensorHandler(pin=17, debounce_ms=debounce_ms, callback=handle_sensor_trigger)

# Real-time timer update loop
def timer_loop():
    while True:
        if timer_engine.state in ["RUNNING", "FINISHED"]:
            current_time = timer_engine.get_current_time()
            socketio.emit("timer_update", current_time)
            if timer_engine.state == "FINISHED":
                time.sleep(1)    # slower update if finished
            else:
                time.sleep(0.016)  # ~60fps
        else:
            time.sleep(0.1)

# daemon=True ensures this thread dies when the main process exits
threading.Thread(target=timer_loop, daemon=True).start()

# HTML Routes
@app.route('/')
def dashboard():
    return render_template('dashboard.html')

@app.route('/operador')
def operator():
    return render_template('operator.html')

@app.route('/ranking')
def ranking():
    return render_template('ranking.html')

# REST API Routes
@app.route('/api/competidores', methods=['GET', 'POST'])
def handle_competidores():
    if request.method == 'GET':
        return jsonify(storage.load("competidores"))
    elif request.method == 'POST':
        data = request.json
        competidores = storage.load("competidores")
        # Ensure ID or UUID
        data['id'] = str(time.time())
        competidores.append(data)
        storage.save("competidores", competidores)
        storage.append_log("CADASTRO", competidor=data.get('nome'))
        return jsonify({"status": "success", "data": data}), 201

@app.route('/api/resultados', methods=['GET'])
def get_resultados():
    return jsonify(storage.load("resultados"))

@app.route('/api/ranking', methods=['GET'])
def get_ranking():
    return jsonify(storage.load("ranking"))

@app.route('/api/estado', methods=['GET'])
def get_estado():
    return jsonify({
        "state": timer_engine.state,
        "competitor": timer_engine.current_competitor,
        "penalties": timer_engine.penalties,
        "dq": timer_engine.dq
    })

@app.route('/api/preparar', methods=['POST'])
def prepare_race():
    data = request.json
    competitor = data.get("competitor")
    if not competitor:
        return jsonify({"error": "Competitor data required"}), 400
    timer_engine.prepare(competitor)
    return jsonify({"status": "success", "state": timer_engine.state})

@app.route('/api/finalizar', methods=['POST'])
def finalize_race():
    # Only used if manual intervention needed, usually sensor stops it
    if timer_engine.state == "RUNNING":
        timer_engine.trigger_sensor()
        return jsonify({"status": "success", "state": timer_engine.state})
    return jsonify({"error": "Not running"}), 400

@app.route('/api/cancelar', methods=['POST'])
def cancel_race():
    timer_engine.cancel()
    return jsonify({"status": "success", "state": timer_engine.state})

@app.route('/api/penalidade', methods=['POST'])
def add_penalty():
    data = request.json
    seconds = data.get("seconds", 0)
    dq = data.get("dq", False)
    
    if dq:
        timer_engine.set_dq(True)
    elif seconds > 0:
        timer_engine.add_penalty(seconds)
        
    return jsonify({"status": "success", "penalties": timer_engine.penalties, "dq": timer_engine.dq})

# Export Routes
@app.route('/api/export/csv')
def export_csv():
    filepath = exporter.export_csv(storage.load("ranking"))
    return send_file(filepath, as_attachment=True)

@app.route('/api/export/excel')
def export_excel():
    filepath = exporter.export_excel(storage.load("ranking"))
    return send_file(filepath, as_attachment=True)

@app.route('/api/export/pdf')
def export_pdf():
    filepath = exporter.export_pdf(storage.load("ranking"))
    return send_file(filepath, as_attachment=True)

# MOCK SENSOR ENDPOINT (For testing on Windows without Hardware)
@app.route('/api/mock_sensor', methods=['POST'])
def trigger_mock():
    sensor.trigger_mock()
    return jsonify({"status": "triggered"})

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)

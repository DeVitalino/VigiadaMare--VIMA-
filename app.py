from pathlib import Path
from flask import Flask, jsonify, request, render_template
from weather import forecast, ForecastUnavailable
from simulator import simulate

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 256 * 1024
ROOT = Path(__file__).resolve().parent


def error(code, message, status):
    return jsonify(error=dict(code=code, message=message)), status


@app.get('/')
def index():
    if (ROOT/'templates'/'index.html').exists():
        return render_template('index.html')
    return ('<h1>MaréGuard — Backend</h1><p>Servidor ativo. Frontend ainda não integrado.</p>'
            '<p><a href="/api/forecast?mode=demo">Testar dados demonstrativos</a></p>'
            '<p><a href="/api/forecast?mode=live">Testar dados reais</a></p>')


@app.get('/api/forecast')
def get_forecast():
    mode = request.args.get('mode', 'live')
    if mode not in ('live', 'demo'):
        return error('INVALID_PARAMETERS', 'mode deve ser live ou demo.', 400)
    try:
        return jsonify(forecast(mode))
    except ForecastUnavailable:
        app.logger.warning('Forecast unavailable (%s)', mode, exc_info=True)
        return error('FORECAST_UNAVAILABLE', 'Não foi possível obter as previsões.', 503)


@app.post('/api/simulate')
def post_simulate():
    try:
        return jsonify(simulate(request.get_json(silent=True)))
    except ValueError as exc:
        return error('INVALID_PARAMETERS', str(exc), 400)


@app.errorhandler(413)
def too_large(_):
    return error('INVALID_PARAMETERS', 'Corpo da solicitação muito grande.', 400)


@app.errorhandler(500)
def internal_error(_):
    return error('INTERNAL_ERROR', 'Erro interno.', 500)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)

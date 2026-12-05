# MaréGuard — Backend v1.0

Protótipo experimental de apoio à simulação de drenagem costeira. Não é um sistema de alerta validado e não controla infraestrutura real.

## Executar (Python 3.10+)
No terminal, na pasta que contém app.py:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Linux/macOS: `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt`, `.venv/bin/python app.py`.
Abra http://127.0.0.1:5000. Se o frontend ainda não tiver sido integrado, a raiz exibe uma página técnica simples.

## Testes
Windows: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
Linux/macOS: `.venv/bin/python -m unittest discover -s tests -v`

Teste manual de previsões em http://127.0.0.1:5000/api/forecast?mode=demo e http://127.0.0.1:5000/api/forecast?mode=live.
O arquivo `test_api.py` executa um teste HTTP com a instância local: `.\.venv\Scripts\python.exe test_api.py` (com servidor em execução).

## Integração (contrato v1.0)
- GET `/` renderiza `templates/index.html` quando o frontend estiver disponível.
- GET `/api/forecast?mode=live` retorna source, region, timezone, updated_at, sea_level_reference, forecast. `mode=demo` usa o cenário local. Não há fallback silencioso.
- POST `/api/simulate` recebe source, sea_level_reference, parameters e forecast. Retorna source, validated (sempre false), summary, reactive, predictive, reduction_percent e timeline.
- Campos, tipos e unidades preservam o contrato da conversa. `critical_start` e `critical_end` são null quando não há intervalo high/critical; se houver, marcam o primeiro e último fim de intervalo horário nessas classes (podem existir lacunas). `risk_level` representa o cenário reativo, não alerta oficial. `reduction_percent` é zero quando não existe extravasamento reativo. `timeline` usa extravasamento de cada intervalo; os totais são acumulados. `updated_at` é horário da obtenção, não emissão do modelo meteorológico.
- `forecast` contém 24 horas consecutivas; a simulação aceita também subconjuntos consecutivos de 1 a 24 horas. O primeiro registro termina na próxima hora inteira; a chuva se refere à hora anterior. Se for 02h30, o primeiro intervalo é 02h–03h, portanto não é uma previsão estritamente futura de 24 horas a partir do minuto atual. Para o protótipo assumimos início na hora cheia anterior. O nível do mar é instantâneo. O modelo interpola entre registros; no primeiro passo mantém o primeiro nível fixo.
- Erros JSON: 400 INVALID_PARAMETERS, 503 FORECAST_UNAVAILABLE, 500 INTERNAL_ERROR.

Exemplo JS (após iniciar o Flask; mesma origem):
```js
const f = await fetch('/api/forecast?mode=demo').then(r => {
  if (!r.ok) throw Error('Falha na previsão');
  return r.json();
});
const parameters = {
  area_m2: 100000, runoff_coefficient: 0.8,
  storage_capacity_m3: 4000, drainage_capacity_m3h: 2400,
  pump_capacity_m3h: 600, initial_volume_m3: 1200
};
const response = await fetch('/api/simulate', {
  method: 'POST', headers: {'Content-Type':'application/json'},
  body: JSON.stringify({source:f.source, sea_level_reference:f.sea_level_reference,
    parameters, forecast:f.forecast})
});
const result = await response.json();
if (!response.ok) throw Error(result.error.message);
console.log(result);
```

## Modelo
Entrada por chuva: P(mm) * A(m²) * C / 1000. Cada hora é dividida em 12 passos de 5 minutos para limitar vazão ao volume disponível. Nível interno hipotético em MSL = -0,4 + 1,0 * (volume/capacidade). Vazão natural = vazão máxima * min(1, sqrt(max(0, diferença de nível)/1 m)). Não há refluxo no modelo. Bombeamento limitado por capacidade e volume disponível, mantendo 5% do reservatório. A bomba tem descarga idealizada, independente da maré. Excedente após as saídas é contabilizado como extravasamento.

Controle reativo hipotético: bombeamento quando o volume disponível atinge 55% da capacidade. Controle preditivo: se a simulação reativa indicar extravasamento, testa todas as janelas horárias contíguas de início e término do bombeamento antecipado (até 300 janelas em 24 horas), escolhendo a estratégia com menor volume extravasado e, em empate, menor volume bombeado. Mantém a estratégia reativa como opção. Não otimiza energia, não é MPC completo, não utiliza o motor SWMM. Risco por pico horário de ocupação: baixo <55%, moderado 55–<85%, elevado 85–<100%, crítico 100% ou extravasamento. Os limiares são experimentais.

Os valores de geometria, capacidade, referência de fundo e limiares são hipotéticos, não medidas de Itapagipe. Não confundir MSL (nível médio global) com datum das tábuas da Marinha. Não há topografia de ruas, rede hidráulica real, validação histórica ou projeção de extensão/profundidade de alagamento. O mapa deve apenas identificar a região de demonstração. A comparação não representa a operação atual da prefeitura. Volume bombeado não equivale diretamente a custo energético.

## Dados
Weather: https://open-meteo.com/en/docs
Marine: https://open-meteo.com/en/docs/marine-weather-api
Coordenadas aproximadas: chuva (-12.93,-38.50), nível do mar (-12.94,-38.53). A previsão oceânica tem limitações costeiras e precisa de validação local. Atribuir dados à Open-Meteo e aos provedores dos modelos conforme documentação/licença. Sem confirmação de cobertura efetiva neste ponto; erro 503 em caso de dados ausentes. O modo demo não depende de internet (a interface deverá guardar suas bibliotecas localmente se quiser funcionar offline).

## Git
Copie os arquivos para o repositório comum. Não substitua `templates/index.html` ou arquivos em static que o frontend já esteja desenvolvendo. As pastas vazias podem ser criadas pelo frontend. Evite abrir portas públicas; para compartilhar na rede local em ambiente de teste, é possível alterar o host para 0.0.0.0, com firewall adequado, sem debug.

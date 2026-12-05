# MaréGuard — revisão do simulador (API v1.0 mantida)

## Integração
Copiar `simulator.py` para a raiz do backend, substituindo a versão anterior.
Copiar `tests/test_simulator_revision.py` para a pasta `tests`.
O ZIP também contém `data/simulation_request.json` (mesmo exemplo anterior) e `data/simulation_response.json` (resultado recalculado); são exemplos para desenvolvimento, não dados reais. Não sobrescrever arquivos de terceiros que já tenham sido editados sem combinar. Nenhum arquivo app.py, weather.py, requirements.txt, frontend ou API foi alterado.

Na raiz do projeto, Windows: `\.venv\Scripts\python.exe` deve ser invocado como `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`. Alternativamente, com Python disponível: `python -m unittest discover -s tests -v`.

## Alterações internas
- O balanço hídrico e os limiares de risco experimentais permanecem iguais.
- Operação reativa permanece a mesma (bombeamento a partir de 55% da capacidade).
- A versão anterior avaliava possíveis horários de início de antecipação, mantendo a autorização até o final da previsão. Agora avalia todas as janelas horárias contíguas de início e fim (300 para 24 horas), além da operação reativa. Fora da janela continua valendo o controle reativo.
- Objetivo lexicográfico: minimizar volume extravasado, depois volume bombeado. Não é MPC completo, nem otimização energética. Não é controle real de bombas.
- Entradas numéricas absurdamente grandes agora são rejeitadas com ValueError, em vez de OverflowError.
- Sem alterações no contrato de API v1.0, incluindo `validated: false` e nomes de campos.

## Resultados calculados com o mesmo cenário hipotético
| Indicador | Reativa | Preditiva original | Preditiva revisada |
|---|---:|---:|---:|
| Extravasamento (m³) | 5063,333 | 4006,667 | 4006,667 |
| Bombeamento (m³) | 3350 | 5156,667 | 4406,667 |

Redução simulada do extravasamento frente à reativa: 20,87%. A revisão economizou 750 m³ de bombeamento frente à versão preditiva original (14,54%), mantendo o extravasamento. A estratégia preditiva revisada ainda bombeia mais que a reativa. Não confundir volume bombeado com consumo de energia nem extravasamento com extensão ou profundidade de alagamento.

## Testes e limites
Oito novos testes automatizados passaram (incluindo comparação em 30 cenários sintéticos, conservação de volume, capacidades máximas, casos extremos, entradas inválidas e estrutura JSON). Os nove testes originais não HTTP também passaram com a revisão; quatro testes HTTP foram ignorados por Flask indisponível no ambiente. Testes das APIs reais ficam com Vitalino.
O modelo usa geometria e capacidades hipotéticas, não simula refluxo ou topografia real, pressupõe descarga idealizada da bomba e não é calibrado para Itapagipe. Os resultados demonstram o algoritmo, não a precisão de previsões de alagamento em Salvador. O risco continua derivado do cenário reativo e indica ocupação/overflow do reservatório hipotético, não alerta oficial.

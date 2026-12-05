# Vigia da Maré — frontend

## Teste independente (sem Flask)

Na pasta que contém `templates` e `static`, execute `python -m http.server 8000` (Windows: `py -m http.server 8000`, se necessário). Abra `http://localhost:8000/templates/index.html`. Não abra o HTML via `file://`: os caminhos precisam de servidor HTTP. O modo Demonstração usa um cenário e um simulador local se o backend não responder. O modo Monitoramento requer o backend real.

## Integração

Copie as pastas `templates` e `static` para a raiz do repositório Flask; não sobrescreva os arquivos da equipe backend. Em `app.py`, GET `/` deve renderizar `index.html` com `render_template('index.html')`. Execute o servidor Flask definido pela equipe backend e acesse a URL indicada (normalmente http://127.0.0.1:5000/).

- GET `/api/forecast?mode=live|demo` — contrato v1.0.
- POST `/api/simulate` — envia `source`, `sea_level_reference`, `parameters` e `forecast`.
- O frontend aceita `summary`, `reactive`, `predictive`, `reduction_percent`, `timeline` e `validated` do contrato. Erros HTTP aparecem na interface. Não há fallback fictício em modo monitoramento.
- Demonstração tenta primeiro o backend; se falhar, usa a simulação JS identificada. Esta não é necessariamente idêntica ao modelo do backend.
- Atualização manual e automática (15 minutos no modo monitoramento). Previsões não são medições ao vivo.

## Bibliotecas

Chart.js 4.4.9 e Leaflet 1.9.4 via jsDelivr; mapa OpenStreetMap. Sem internet os gráficos usam SVG local e o mapa é substituído por um esquema ilustrativo. Se a equipe quiser bibliotecas locais, baixe os arquivos oficiais e ajuste os caminhos do HTML; tiles online ainda exigem internet.

## Arquivos

- templates/index.html: estrutura, componentes, textos e marca.
- static/css/style.css: layout, paleta, responsividade.
- static/js/dashboard.js: integrações, gráficos, mapa, eventos.
- static/js/demo.js: cenário local, balanço hídrico experimental, fallback.

## Limitações

Cenário hipotético sem calibração; ações preventivas são sugestões para avaliação técnica, não instruções de operação. Localização aproximada, sem áreas de alagamento validadas. O modelo local assume passos horários e uma relação simplificada entre nível do mar e vazão de saída. A janela crítica indica o primeiro e último intervalo com extravasamento, não necessariamente um período contínuo. Não representa alertas oficiais.

## Cenários personalizados (v2)
A seção Chuva e maré permite ajustar os picos da série de chuva (escala proporcional) e de nível do mar MSL (deslocamento da curva), ou selecionar quatro cenários predefinidos. A aplicação dos controles recalcula as duas estratégias. A origem permanece `demo`; se o backend estiver acessível, o POST envia a série modificada no contrato v1.0, sem campos novos. O modo Monitoramento não permite alterar previsões reais. A versão HTML independente usa o motor local e não consulta Flask.

## v3 — apresentação e reprodução
- Reprodução horária com controles de avanço, pausa e seleção. Dois esquemas hidráulicos refletem os volumes/extravasamentos calculados; o nível interno é percentual de armazenamento, não profundidade geográfica. O motor local oferece campos horários opcionais `reactive_pumped_m3` e `predictive_pumped_m3`; se ausentes no backend, a interface indica que o bombeamento horário não foi informado. Nenhuma alteração obrigatória ao contrato v1.0.
- Exportação de relatório HTML com opção de imprimir/salvar em PDF; inclui os parâmetros efetivamente usados e a série horária. Modo apresentação com tela cheia quando suportada.
- Camada opcional de cursos d’água OSM via Overpass, consultada apenas mediante clique. Não é uma rede oficial nem um mapa de risco. Depende da internet; não foram adicionadas manchas de inundação.
- Para Windows, extraia tudo e execute INICIAR.bat. HTML independente incluído para demonstração offline. Ao integrar, copie somente templates e static.

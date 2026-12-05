# Vigia da Maré (VIMA) — protótipo integrado

Projeto de hackathon para Salvador, inicialmente planejado como MaréGuard. Backend Python (Flask), modelo de balanço hídrico revisado e frontend v3. Região de estudo: Itapagipe, Cidade Baixa. **Modelo experimental, sem calibração local; não é alerta oficial.**

## 1. Executar no Windows

1. Extraia **todo** o ZIP em uma pasta (não execute de dentro do ZIP).
2. Abra `INICIAR.bat` com dois cliques. O navegador deverá abrir em `http://127.0.0.1:5000/`. Mantenha o terminal aberto.
3. O site abre em Demonstração. Para previsões reais, clique em Monitoramento; a conexão externa e as dependências devem estar disponíveis.

O iniciador usa Flask quando disponível. Se estiver sem dependências, usa um servidor HTTP local de reserva com o mesmo simulador Python, sem trocar o contrato. Sem `requests`/dados de fuso, o servidor de reserva oferece a demonstração e responde 503 ao monitoramento. Não instala nada automaticamente. Sem Python, o `.bat` abre o HTML independente.

### Instalação recomendada para o modo online

No PowerShell, dentro da pasta do projeto:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Se `py` não existir, use `python` na primeira linha. Abra http://127.0.0.1:5000/. Se já houver ambiente virtual com dependências, pode executar diretamente `python app.py` nesse ambiente. Linux/macOS: `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt`, `.venv/bin/python app.py`.

Se o navegador não abrir sozinho, digite a URL. Se a porta 5000 estiver ocupada, encerre a instância anterior do projeto ou execute `python servidor_reserva.py --port 5001` para abrir a reserva nessa outra porta.

## 2. Plano B — totalmente offline

Abra diretamente `Vigia-da-Mare-Demonstracao.html` no Chrome ou Edge. Nenhum servidor, instalação ou internet é necessário. O arquivo incorpora CSS, JavaScript, cenário e gráficos SVG; o mapa é esquemático. O motor JavaScript reproduz o algoritmo Python rev. 2. Monitoramento real não está disponível nesse HTML. Os resultados do cenário padrão são os mesmos dentro da precisão de arredondamento.

## 3. Roteiro curto de demonstração

- Abra o modo **Demonstração** (cenário padrão: chuva máxima 40 mm/h; pico do nível do mar 0,9 m MSL). A chuva e o nível do mar variam no tempo; os parâmetros hidráulicos são hipotéticos.
- Mostre os gráficos e a linha do tempo. Clique em **Evolução** e reproduza a simulação hora a hora; o nível interno é fração do armazenamento, não altura real da inundação nas ruas.
- Em **Simulador**, compare o extravasamento reativo e preditivo: 5.063,333 e 4.006,667 m³; redução 20,87%, exclusiva deste cenário. Volume bombeado: 3.350 e 4.406,667 m³. O preditivo revisado bombeia 750 m³ a menos do que a versão preditiva anterior.
- Para mostrar a influência da maré, selecione “Chuva forte · maré mais baixa”, depois “Chuva forte · maré alta”. Compare mantendo os parâmetros iguais. Os controles de chuva e maré recalculam a série e o modelo; os números mudam.
- Clique em **Demonstração** para recuperar a série inicial (se alterou a infraestrutura, restaure também os parâmetros).
- Se houver conexão, mostre **Monitoramento**. Se as APIs falharem, volte à demonstração. Não apresente dados de demonstração como reais.
- Exportar relatório gera um HTML com resultados; pode ser impresso/salvo como PDF pelo navegador. Modo apresentação depende do suporte a tela cheia do navegador.

## 4. Contrato e arquitetura

`app.py` e `weather.py` preservados; `simulator.py` mantém o modelo revisado com 12 subpassos por hora e busca de até 300 janelas de antecipação. Endpoints GET `/`, GET `/api/forecast?mode=live|demo` e POST `/api/simulate`. Todos os campos obrigatórios do contrato v1.0 são preservados. Foram adicionados **dois campos opcionais** por intervalo de `timeline`: `reactive_pumped_m3` e `predictive_pumped_m3`, já previstos pelo frontend v3 para a animação. Nenhum consumidor anterior precisa alterá-los. Exemplos em `data/` atualizados. A interface usa o servidor Python no modo integrado e o modelo JS equivalente apenas no modo offline ou em contingência demonstrativa identificada. Não faz fallback fictício no modo monitoramento.

O frontend v3 foi mantido com sua identidade visual. Gráficos e mapa esquemático não dependem de CDN; Chart.js, Leaflet, tiles OSM e cursos d'água são melhorias opcionais online e não bloqueiam a inicialização. O mapa não delimita áreas de alagamento.

## 5. Testes e limites

```powershell
python -m unittest discover -s tests -v
python test_api.py
```

O segundo comando exige servidor ativo na porta 5000 e `requests`. Teste adicional opcional com Node.js instalado: `python tests/check_js_parity.py`. Resultado desta revisão em `RESULTADOS_TESTES.txt`.

A instalação de Flask e o acesso às APIs externas não foram possíveis no ambiente de integração (restrições de dependências e DNS). Testamos os endpoints do servidor Python de reserva via HTTP real e a interface Chromium em documento local injetado, usando uma ponte de teste para os endpoints, pois o navegador do ambiente bloqueia navegação por política. A execução Flask com rede real, bibliotecas online do mapa e fluxo real do navegador devem ser confirmados no computador da equipe. Não há validação hidráulica, topografia detalhada, capacidade real de canais, refluxo ou controle de equipamentos. O nível do mar MSL previsto não é medição local. Os rótulos de risco representam exclusivamente o cenário simulado. A janela de atenção indica o primeiro e último intervalo elevado/crítico, que podem não ser consecutivos. As ações são recomendações para avaliação técnica, não ordens de bombeamento.

Documentação de origem preservada em `README_BACKEND.md`, `README_FRONTEND_ORIGINAL.md`, `REVISAO_SIMULADOR.md` e `INTEGRACAO.md` (etapas anteriores).

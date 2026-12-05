# Registro da integração

Base: ZIP VigiadaMare--VIMA-(1).zip. Os arquivos Python de Vitalino coincidem com os originais, desconsiderando finais de linha; preservados app.py, weather.py, requirements.txt e testes originais. Substituído simulator.py pela revisão 2, adicionados os testes da revisão, recalculado data/simulation_response.json, atualizado README e incluído .env no gitignore. Não foram incluídos metadados .git nem caches. O contrato v1.0 permanece inalterado.

## Testes nesta integração
- 21 testes coletados: 17 passaram e 4 ignorados por ausência de Flask.
- Compilação Python: aprovada.
- Consultas reais às duas APIs: bloqueadas por falha de resolução DNS neste ambiente; não é evidência de indisponibilidade das APIs.
- Resultado do cenário demo: reativo 5063.333 m³ de extravasamento; preditivo 4006.667 m³; redução 20.87%.

## Pendências
- Instalar dependências e executar `python -m unittest discover -s tests -v` em ambiente com Flask.
- Com servidor rodando, executar `python test_api.py` e testar `/api/forecast?mode=live`.
- Integrar frontend em templates/ e static/ e validar no navegador.
- Modelo experimental, sem validação hidráulica local.

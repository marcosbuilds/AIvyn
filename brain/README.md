# Brain

Brain é o runtime e o ambiente de pesquisa que treina, avalia e entrega modelos
com evidência prática de qualidade e velocidade. **Loran é o primeiro modelo da
Brain.** Seu papel é coordenar agentes especializados: os especialistas fazem o
trabalho de domínio e produzem linguagem; Loran decide quais chamar, em que
ordem, quando verificar, pedir esclarecimento, continuar ou encerrar. Os pesos
de Loran não precisam conter o conhecimento de cada especialista nem aprender
português para cumprir esse papel.

## Versão e estado do Loran

- Identificação de trabalho inicial: **Loran 0.0-alpha.1**.
- Não há lançamento estável nem versão aprovada para produção.
- `v1` e `v2` em nomes de experimentos ou checkpoints são rótulos históricos
  de artefatos de pesquisa; não são versões lançadas do Loran.
- Checkpoints, regras experimentais e desempenho em dados sintéticos não
  promovem uma versão. Promoção ou regressão depende de resultado prático
  medido em tarefas reais, comparado a baselines, com qualidade e custo/tempo
  observados de ponta a ponta.

Os estudos atuais não mostram que os pesos de Loran melhoram o resultado contra
uma regra fixa. O piloto sintético v1 aprendeu um sinal explícito que a regra
fixa já usa. Os checkpoints de desenvolvimento chamados v2 escolheram uma
estratégia constante nas famílias testadas. O treinador candidate-level mais
novo ainda não tem dados contrafactuais adequados para treinar. As avaliações
práticas disponíveis são pequenas ou incompletas; não aprovam promoção. Veja
[diagnósticos de treino e custo](experiments/loran_model/RESULTS.md) e
[estudos em tarefas de código](experiments/loran_codex/MXC_RESULTS.md).

## Componentes presentes

- `braincore/`: runtime Python ativo do laboratório. Ainda não executa Loran
  como controlador neural integrado.
- `runtime/`: protótipo Rust separado, versão de runtime `0.1.8`; não é uma
  versão do Loran e não contém seus pesos.
- `loran/`: contrato experimental de observação e ação.
- `experiments/`: baselines, protocolos, dados e resultados de pesquisa. Os
  resultados devem ser lidos com seus limites; não são lançamentos de modelo.
- `local/`: pesos, dados, logs e estado da máquina, fora do Git e de deploy.

## Verificação local

No PowerShell, a partir desta pasta:

```powershell
..\backend\.venv\Scripts\python.exe -m unittest discover -s tests -v
..\backend\.venv\Scripts\python.exe -m unittest discover -s experiments\baselines\v04\tests -v
```

Testes de runtime verificam contratos de software; não demonstram qualidade
prática, ganho dos pesos ou prontidão de produção. A integração de Loran só
deve ser considerada depois de demonstrar ganho prático replicado sobre
baselines, com qualidade e velocidade medidas e um caminho reversível de
execução.

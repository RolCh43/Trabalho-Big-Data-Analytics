# Monitoramento de Segurança Pública e Feminicídio Interseccional

**Pipeline de Big Data em nuvem a custo zero, da ingestão ao dashboard, que mede a desigualdade racial nos homicídios de mulheres no Brasil, cruzando gênero, raça/cor, idade e território.**

> Disciplina **Big Data e Analytics** · Alinhado à **ODS 5 (Igualdade de Gênero)** e à **ODS 18 (Igualdade Étnico-Racial)**
> **Equipe:** Roldão Pitra · Gustavo Anselmo 



### O projeto em 1 minuto

| | |
| --- | --- |
| **Pergunta** | Quanto maior é o risco de uma mulher negra ser assassinada, em comparação com uma mulher não negra, e onde essa desigualdade é maior? |
| **Dados** | SIM/DataSUS (óbitos por agressão, CID-10 X85–Y09) + Censos 2010 e 2022 do IBGE (população feminina por raça/cor e idade) |
| **Pipeline** | Python (pandas com leitura em pedaços) → Parquet → PostgreSQL na Aiven (modelo estrela) → Streamlit |
| **Infraestrutura** | Aiven for PostgreSQL (plano gratuito) provisionado via **Terraform** |
| **Volume** | Mais de 1 milhão de registros por ano no SIM → banco final com poucos MB, sem nenhum registro individual |
| **Indicadores** | Taxa por 100 mil mulheres, razão de taxas negra/não negra, taxa de mulheres indígenas, participação das negras nos óbitos |

---

## Sumário

1. [Mapa de atendimento ao guia do projeto](#1-mapa-de-atendimento-ao-guia-do-projeto)
2. [Etapa 1: Negócio, escopo e LGPD](#2-etapa-1-negócio-escopo-e-lgpd)
3. [Arquitetura da solução](#3-arquitetura-da-solução)
4. [Conceitos de Big Data: 5 V's e tipos de dados](#4-conceitos-de-big-data-5-vs-e-tipos-de-dados)
5. [Etapa 2: Ingestão e classificação dos dados](#5-etapa-2-ingestão-e-classificação-dos-dados)
6. [Etapa 3: Limpeza e tratamento (ETL)](#6-etapa-3-limpeza-e-tratamento-etl)
7. [Etapa 4: Modelagem e armazenamento](#7-etapa-4-modelagem-e-armazenamento)
8. [Etapa 5: Regras de negócio e métricas interseccionais](#8-etapa-5-regras-de-negócio-e-métricas-interseccionais)
9. [Etapa 6: Dashboard dinâmico](#9-etapa-6-dashboard-dinâmico)
10. [Infraestrutura como código e segurança](#10-infraestrutura-como-código-e-segurança)
11. [Qualidade dos dados (Veracidade)](#11-qualidade-dos-dados-veracidade)
12. [Guia de reprodução (Deployment Guide)](#12-guia-de-reprodução-deployment-guide)
13. [Estrutura do repositório](#13-estrutura-do-repositório)
14. [Limitações](#15-limitações)
15. [Trabalhos futuros](#16-trabalhos-futuros)
16. [Referências](#19-referências)

---

## 1. Mapa de atendimento ao guia do projeto

### 1.1 Barema de avaliação

| # | Critério | Pontos | Onde está neste projeto |
| --- | --- | --- | --- |
| 1 | Arquitetura e engenharia em nuvem (Aiven & IaC) | 2,5 | [Seção 3](#3-arquitetura-da-solução) · [Seção 10](#10-infraestrutura-como-código-e-segurança) · pasta `terraform/` |
| 2 | Pipeline de dados, tratamento e modelagem de banco | 2,5 | [Seção 6](#6-etapa-3-limpeza-e-tratamento-etl) · [Seção 7](#7-etapa-4-modelagem-e-armazenamento) · [Seção 11](#11-qualidade-dos-dados-veracidade) · pasta `etl/` |
| 3 | Regras de negócio e conceitos teóricos (5 V's, tipos de dados, LGPD) | 1,5 | [Seção 8](#8-etapa-5-regras-de-negócio-e-métricas-interseccionais) · [Seção 4](#4-conceitos-de-big-data-5-vs-e-tipos-de-dados) · [Seção 2.5](#25-conformidade-legal-lgpd-e-dados-abertos) |
| 4 | Relevância analítica (ODS 5 & 18): cruzamento gênero × raça/cor | 1,5 | [Seção 2](#2-etapa-1-negócio-escopo-e-lgpd) · [Seção 8.3](#83-agrupamentos-de-raçacor) · [Seção 8.5](#85-gênero-como-recorte-do-estudo-e-não-como-filtro)  |
| 5 | Dashboard dinâmico e interatividade | 1,0 | [Seção 9](#9-etapa-6-dashboard-dinâmico) · link no topo |
| 6 | Documentação (README) e apresentação | 1,0 | Este documento · [Seção 12](#12-guia-de-reprodução-deployment-guide) |

### 1.2 As 6 etapas obrigatórias

| Etapa | Entrega no projeto | Seção |
| --- | --- | --- |
| 1. Negócio & LGPD | Problema interseccional, valor gerado, conformidade legal | [2](#2-etapa-1-negócio-escopo-e-lgpd) |
| 2. Ingestão & tipagem | `extract_sim.py` (CSV) e `extract_sidra.py` (API JSON) | [5](#5-etapa-2-ingestão-e-classificação-dos-dados) |
| 3. ETL & tratamento | Padronização de colunas, nulos, tipos, duplicatas, otimização de volume | [6](#6-etapa-3-limpeza-e-tratamento-etl) |
| 4. Modelagem BD | Modelo estrela no PostgreSQL + view analítica | [7](#7-etapa-4-modelagem-e-armazenamento) |
| 5. Regras de negócio | 14 regras numeradas (RN-01 a RN-14) | [8](#8-etapa-5-regras-de-negócio-e-métricas-interseccionais) |
| 6. Dashboard dinâmico | Filtros cruzados (ano, região, UF, raça/cor, faixa etária), seletor de métricas e agrupamentos, drill-down, 5 KPIs | [9](#9-etapa-6-dashboard-dinâmico) |

### 1.3 Entregáveis obrigatórios

| Entregável | Status |
| --- | --- |
| Pasta `/etl` (extração, limpeza, regras de negócio e carga) | ✅ |
| Pasta `/terraform` (`main.tf`, `variables.tf`, `outputs.tf`) | ✅ |
| Pasta `/dashboard` (Streamlit) | ✅ |
| README: diagrama da arquitetura | ✅ [Seção 3](#3-arquitetura-da-solução) |
| README: análise dos 5 V's | ✅ [Seção 4.1](#41-os-5-vs-aplicados-ao-dataset) |
| README: classificação dos tipos de dados | ✅ [Seção 4.2](#42-classificação-dos-tipos-de-dados) |
| README: dicionário de dados e regras de negócio | ✅ [Seções 7.4](#74-dicionário-de-dados) e [8](#8-etapa-5-regras-de-negócio-e-métricas-interseccionais) |
| README: justificativa do banco (relacional × não relacional) | ✅ [Seção 7.1](#71-justificativa-da-escolha-do-banco-relacional--não-relacional) |
| README: guia de reprodução passo a passo | ✅ [Seção 12](#12-guia-de-reprodução-deployment-guide) |
| Dashboard online com no mínimo 4 KPIs | ✅ 5 KPIs · link no topo |

---

## 2. Etapa 1: Negócio, escopo e LGPD

### 2.1 Contexto

A violência letal contra mulheres no Brasil tem **cor**. Segundo o *Atlas da Violência 2025* (Ipea/FBSP):

- em 2023, **2.662 mulheres negras** foram vítimas de homicídio, **68,2%** dos homicídios femininos;
- a taxa de mulheres negras foi de **4,3 por 100 mil**, contra **2,5** entre não negras. O risco é cerca de **1,7 vez maior**;
- entre 2013 e 2023, a taxa caiu **26,5% para as não negras** e só **20,4% para as negras**.

A edição de 2026 (dados de 2024) mantém o padrão: 2.457 mulheres negras assassinadas (67,5% do total), com taxa de 4,0 contra 2,4 por 100 mil.

### 2.2 O problema interseccional

Gênero e raça não atuam separadamente: **a mulher negra está na interseção de duas desigualdades**. Os números costumam aparecer em relatórios estáticos (PDF), com pouca possibilidade de explorar recortes por região, estado, faixa etária e ano. Falta uma ferramenta **interativa, reprodutível e atualizável** que mostre **onde** e **para quem** o risco é maior.

**Pergunta central:** *quanto maior é o risco de uma mulher negra ser vítima de homicídio, em comparação com uma mulher não negra, e como essa desigualdade varia por região, estado, faixa etária e ao longo do tempo?*

### 2.3 Valor gerado

| Público | Pergunta que o painel responde | Recurso do painel |
| --- | --- | --- |
| **Gestores públicos** (segurança, políticas para mulheres e igualdade racial) | Em quais estados e faixas etárias a desigualdade é maior e onde priorizar a prevenção? | Razão negra/não negra + drill-down Região → UF → Faixa etária |
| **Pesquisadores e jornalistas** | A desigualdade está diminuindo ao longo do tempo? | Evolução anual com população corrigida ano a ano (RN-08) |
| **Movimentos de mulheres negras e indígenas** | Qual é o risco das mulheres indígenas, que somem no agrupamento "não negra"? | KPI de taxa de indígenas + agrupamento com 3 categorias |
| **Monitoramento das ODS** | O país avança na meta 5.2 (eliminar a violência contra mulheres) e na ODS 18? | Taxas por 100 mil comparáveis entre anos |

**Valor social:** transforma microdados públicos dispersos em evidência acessível para orientar políticas de enfrentamento da violência de gênero e do racismo.

**Valor econômico:** ajuda a direcionar recursos públicos de prevenção (delegacias da mulher, casas-abrigo, campanhas) para onde o risco é maior, com uma solução de custo zero (plano gratuito e ferramentas abertas).

### 2.4 Escolha das fontes: por que o SIM como base principal

O tema indica os microdados do **SINESP** e as estatísticas do **MJSP**. Avaliamos essa base e adotamos o **SIM (DataSUS)** como fonte principal do indicador, por três motivos técnicos:

| Critério | SINESP (registros policiais) | SIM (Declarações de Óbito) |
| --- | --- | --- |
| **Raça/cor da vítima** | ❌ Não informa: as vítimas vêm só por sexo (feminino, masculino, não informado) | ✅ Informa (`RACACOR`) |
| **Idade da vítima** | Pouco preenchida no recorte de vítimas | ✅ Informa (`IDADE`) |
| **Cobertura** | Depende do envio dos estados; há UFs e anos sem dados | Cobertura nacional e contínua |
| **Definição do evento** | "Feminicídio" depende da tipificação policial de cada UF | Causa básica pela CID-10, padrão internacional |
| **Série histórica** | Feminicídio disponível a partir de anos diferentes em cada UF | Série longa e homogênea |

**Sem raça/cor não existe análise interseccional.** Isso tornaria impossível cumprir a ODS 18 e o critério 4 do barema. O SIM é a mesma fonte usada pelo *Atlas da Violência* para homicídios por raça/cor.

O registro de saúde também funciona como um **indicador de segurança pública independente da classificação policial**: ele conta todas as mulheres mortas por agressão, tenham ou não sido registradas como feminicídio. A integração do SINESP como fonte complementar (comparar "feminicídios registrados pela polícia" com "homicídios de mulheres no SIM") está prevista em [Trabalhos futuros](#16-trabalhos-futuros).

### 2.5 Conformidade legal (LGPD e dados abertos)

| Aspecto | Fundamento | Aplicação no projeto |
| --- | --- | --- |
| **Dados abertos** | Lei de Acesso à Informação (Lei nº 12.527/2011) e Política de Dados Abertos (Decreto nº 8.777/2016) | Só bases oficiais públicas: OpenDataSUS e API SIDRA do IBGE |
| **Dados pessoais sensíveis** | LGPD, art. 5º, II: raça/cor e saúde são dados sensíveis | Os microdados do SIM chegam **sem nome, CPF, endereço ou número da declaração** |
| **Dados de acesso público** | LGPD, art. 7º, § 3º: o uso deve respeitar a finalidade, a boa-fé e o interesse público | Finalidade estatística de interesse público, alinhada às ODS |
| **Necessidade (minimização)** | LGPD, art. 6º, III | Só **6 das cerca de 90 colunas** do SIM são lidas; data de nascimento, município de ocorrência, escolaridade e estado civil nunca entram em memória |
| **Anonimização** | LGPD, art. 12: dados anonimizados não são dados pessoais | Agregação por ano × UF × raça/cor × faixa etária **antes** da carga; **nenhum registro individual vai para a nuvem** |
| **Risco de reidentificação** | Boas práticas de controle estatístico | Combinações pequenas monitoradas (check 4); o KPI de indígenas avisa quando há poucos casos |
| **Segurança** | LGPD, art. 6º, VII | Credenciais fora do código; conexão criptografada com o banco ([Seção 10.4](#104-segurança-da-informação)) |

---

## 3. Arquitetura da solução

```mermaid
flowchart LR
    subgraph Fontes["Fontes de dados abertos"]
        SIM["SIM / OpenDataSUS<br/>CSV compactado (.zip)"]
        IBGE["IBGE / API SIDRA<br/>JSON"]
    end

    subgraph ETL["Ingestão e ETL em Python"]
        E["Extract<br/>extract_sim.py<br/>extract_sidra.py"]
        T["Transform<br/>transform_sim.py<br/>transform_ibge.py"]
        L["Load<br/>load.py"]
        V["Validação<br/>valida_carga.py"]
    end

    subgraph Aiven["Aiven (PaaS, plano gratuito)"]
        PG[("PostgreSQL<br/>modelo estrela")]
    end

    ST["Dashboard Streamlit<br/>Streamlit Community Cloud"]
    TF["Terraform<br/>Infraestrutura como Código"]

    TF -- "provisiona" --> PG
    SIM --> E
    IBGE --> E
    E -- "bronze: dados brutos" --> T
    T -- "prata: arquivos Parquet" --> L
    L -- "ouro: tabelas e view" --> PG
    PG --> V
    PG -- "view vw_taxas" --> ST
```

### 3.1 Camadas de dados

| Camada | Conteúdo | Onde fica | Formato |
| --- | --- | --- | --- |
| **Bronze** (bruto) | Exatamente como veio da fonte | `data/sim/*.zip`, `data/ibge_raw.json` | CSV e JSON |
| **Prata** (tratado) | Limpo, padronizado e agregado | `data/sim_agregado.parquet`, `data/ibge_populacao.parquet` | Parquet (colunar) |
| **Ouro** (servido) | Modelado para consulta analítica | Tabelas `dim_*`, `fato_*` e a view `vw_taxas` | PostgreSQL |

### 3.2 Serviços em nuvem (modelos de serviço)

| Serviço | Modelo | Papel | Custo |
| --- | --- | --- | --- |
| **Aiven for PostgreSQL** | PaaS (banco de dados gerenciado) | Armazenamento da camada ouro | Plano gratuito |
| **Streamlit Community Cloud** | PaaS (hospedagem de aplicação) | Publicação do dashboard | Gratuito |
| **GitHub** | SaaS | Versionamento de código e infraestrutura | Gratuito |
| **Terraform** | Ferramenta de IaC (roda localmente) | Provisionamento declarativo da Aiven | Gratuito |

### 3.3 Por que ETL, e não ELT

O SIM tem **mais de 1 milhão de registros por ano**, com cerca de 90 colunas. O PostgreSQL gratuito da Aiven tem **1 GB**. Transformar **antes** de carregar garante que:

- o banco receba só alguns milhares de linhas agregadas e ocupe poucos MB;
- **nenhum dado individual vá para a nuvem** (LGPD).

### 3.4 Tecnologias

| Camada | Tecnologia | Função |
| --- | --- | --- |
| Linguagem | Python 3.10+ | Pipeline e dashboard |
| Ingestão | `requests` | Download do SIM e consulta à API do IBGE |
| Processamento | `pandas` (chunking), `numpy` | Limpeza, agregação e interpolação |
| Armazenamento intermediário | `pyarrow` (Parquet) | Formato colunar que preserva os tipos |
| Banco de dados | PostgreSQL (Aiven) | Modelo estrela e view analítica |
| Acesso ao banco | `SQLAlchemy`, `psycopg2` | Conexão e carga transacional |
| IaC | Terraform + provider Aiven | Provisionamento do banco |
| Visualização | Streamlit + Plotly | Dashboard interativo |
| Configuração | `python-dotenv` / `st.secrets` | Credenciais fora do código |

---

## 4. Conceitos de Big Data: 5 V's e tipos de dados

### 4.1 Os 5 V's aplicados ao dataset

| V | Como aparece no dataset | Como a arquitetura trata |
| --- | --- | --- |
| **Volume** | Mais de 1 milhão de óbitos por ano no SIM, cerca de 90 colunas, 10 anos de dados (2015–2024) | Leitura em pedaços de 200 mil linhas, só 6 colunas, `.zip` lido sem descompactar, **agregação** antes da carga. O banco final ocupa poucos MB, bem abaixo de 1 GB |
| **Velocidade** | O SIM tem base consolidada por ano e versões preliminares durante o ano seguinte | Processamento em **lote** (*batch*), adequado à frequência da fonte. Scripts idempotentes e com código de erro, prontos para agendamento (ex.: GitHub Actions) |
| **Variedade** | CSV compactado com separador `;` e codificação latin-1 (SIM); JSON de API (IBGE); saída relacional | Leitor unificado (`sim_io.py`) que detecta separador e formato; normalização para Parquet; modelo estrela |
| **Veracidade** | Raça/cor ignorada, idade ignorada, UF inválida, datas vazias, mudanças na autodeclaração racial entre Censos | Validações em todas as etapas, descartes contados, bloqueio de ano duplicado, **população anual interpolada** (RN-08), 6 testes pós-carga e comparação com o Atlas da Violência |
| **Valor** | Evidência para políticas de enfrentamento da violência de gênero e do racismo (ODS 5 e 18) | Taxas, razões e drill-down que mostram onde e para quem o risco é maior |

### 4.2 Classificação dos tipos de dados

| Tipo | Onde aparece | Tratamento |
| --- | --- | --- |
| **Estruturado** | Microdados do SIM (CSV tabular, esquema fixo de colunas); tabelas do PostgreSQL | Lido com pandas em pedaços; convertido para o modelo estrela |
| **Semiestruturado** | Resposta da API SIDRA (JSON: lista de objetos com chaves `D1C`, `D1N`, `D3N`, `V`…, sendo o 1º objeto o cabeçalho com o significado de cada chave) | `transform_ibge.py` interpreta o cabeçalho, renomeia as chaves e achata o resultado numa tabela |
| **Não estruturado** | Não utilizado | Textos livres (boletins de ocorrência, notícias) não são públicos de forma padronizada e poderiam conter dados pessoais. O dicionário do SIM (PDF) serviu só como documentação |

---

## 5. Etapa 2: Ingestão e classificação dos dados

### 5.1 SIM: Sistema de Informações sobre Mortalidade (numerador)

| Item | Descrição |
| --- | --- |
| **Responsável** | Ministério da Saúde / DataSUS |
| **Acesso** | OpenDataSUS, arquivo "Mortalidade Geral" de cada ano |
| **Origem** | Declaração de Óbito, preenchida pelo médico |
| **Granularidade** | 1 linha = 1 óbito |
| **Formato** | CSV dentro de `.zip`, separador `;`, latin-1 |
| **Período** | 2015 a 2024 (2015 é o ano da Lei do Feminicídio, Lei nº 13.104/2015) |
| **Script** | `etl/extract_sim.py` |

**Funcionamento do `extract_sim.py`:**
- **Download em fluxo** (blocos de 1 MB), com memória constante.
- Grava em `.part` e só renomeia para `.zip` **depois de validar** o arquivo.
- **Pula anos já baixados** (idempotência) e **tenta de novo até 3 vezes**, com espera crescente.
- Termina com **código de erro** se algum ano falhar, o que permite automação.

```bash
python etl/extract_sim.py              # 2015 a 2024
python etl/extract_sim.py 2022         # um ano
python etl/extract_sim.py 2018 2024    # intervalo
```

### 5.2 IBGE: Censo Demográfico, tabela SIDRA 9606 (denominador)

| Item | Descrição |
| --- | --- |
| **Responsável** | IBGE |
| **Acesso** | API SIDRA (`apisidra.ibge.gov.br`) |
| **Tabela** | 9606: população residente por cor ou raça, sexo e idade |
| **Recorte** | Mulheres, por UF, raça/cor e idade simples |
| **Anos** | **2010 e 2022**, com as mesmas categorias, o que permite estimar os anos intermediários |
| **Formato** | JSON |
| **Script** | `etl/extract_sidra.py` (uma requisição por ano, respeitando o limite da API) |

---

## 6. Etapa 3: Limpeza e tratamento (ETL)

### 6.1 Scripts e ordem de execução

| Ordem | Script | Fase | Entrada | Saída |
| --- | --- | --- | --- | --- |
| 1 | `extract_sidra.py` | Extract | API SIDRA | `data/ibge_raw.json` |
| 2 | `extract_sim.py` | Extract | OpenDataSUS | `data/sim/*.zip` |
| 3 | `inspect_sim.py` | Exploração | zips do SIM | Relatório de qualidade na tela |
| 4 | `transform_ibge.py` | Transform | `ibge_raw.json` | `ibge_populacao.parquet` |
| 5 | `transform_sim.py` | Transform | zips do SIM | `sim_agregado.parquet` |
| 6 | `calcula_taxas.py` | Conferência | parquets | Taxas e razões na tela |
| 7 | `load.py` | Load | parquets + JSON | PostgreSQL |
| 8 | `valida_carga.py` | Validação | PostgreSQL | 6 testes |

O módulo `sim_io.py` concentra a leitura do SIM (`.zip` ou `.csv`, detecção de separador, leitura em pedaços). Assim, a exploração e a transformação leem os arquivos **exatamente do mesmo jeito**.

### 6.2 Padronização de nomes de colunas

Os códigos das fontes viram nomes descritivos em `snake_case`, iguais nas duas bases:

| Fonte | Coluna original | Coluna padronizada |
| --- | --- | --- |
| SIM | `DTOBITO` | `ano` |
| SIM | `CODMUNRES` | `uf_cod` |
| SIM | `RACACOR` | `raca_cor` |
| SIM | `IDADE` | `faixa_etaria` |
| SIM | (contagem de linhas) | `obitos` |
| IBGE | `D1C` / `D1N` | `uf_cod` / `uf_nome` |
| IBGE | `D3N` | `ano` |
| IBGE | `D4N` | `raca_cor` |
| IBGE | `D6N` | `idade_nome`, depois `faixa_etaria` |
| IBGE | `V` | `valor`, depois `populacao` |

### 6.3 Conversão de tipos

| Campo | Tipo na fonte | Conversão | Tipo final |
| --- | --- | --- | --- |
| Todos do SIM | Texto | Lidos como texto (`dtype=str`) para preservar zeros à esquerda | — |
| `DTOBITO` | Texto `ddmmaaaa` | 4 últimos caracteres → número | `SMALLINT` (`ano`) |
| `IDADE` | Texto codificado (unidade + valor) | Decodificação → anos → faixa | `TEXT` categórico |
| `RACACOR` | Código `1`–`5` | Mapeamento para o nome da categoria | `TEXT` categórico |
| `CODMUNRES` | Texto de 6 dígitos | 2 primeiros dígitos | `CHAR(2)` |
| `V` (IBGE) | Texto, com `-` para zero | `-` → `0`, depois número (erro se houver outro símbolo) | `INTEGER` |
| População estimada | Decimal (interpolação) | Arredondamento | `INTEGER` |

### 6.4 Tratamento de nulos e valores inválidos

| Situação | Decisão | Justificativa |
| --- | --- | --- |
| `RACACOR` vazio ou fora de 1–5 | Vira categoria `Ignorado` (mantido) | Não imputar raça; a quantidade é monitorada e fica fora das taxas |
| `IDADE` ignorada | Removido e contado (`idade_ignorada`) | Sem idade não há faixa etária nem denominador |
| `CODMUNRES` vazio ou UF inexistente | Removido e contado (`uf_invalida`) | Sem UF não há denominador |
| `DTOBITO` vazio ou inválido | Removido e contado (`data_invalida`) | Sem ano não há série temporal |
| `-` na tabela do IBGE | Convertido para `0` | No SIDRA, `-` significa zero absoluto |
| Outros símbolos do IBGE (`...`, `X`) | Script para com erro | Melhor falhar do que gravar dado errado |

**Não há imputação estatística:** imputar raça/cor ou idade criaria vítimas "estimadas" e distorceria justamente as variáveis da análise interseccional.

### 6.5 Duplicatas

| Nível | Tratamento |
| --- | --- |
| **Arquivo** | O `transform_sim.py` **para com erro** se o mesmo ano aparecer em dois arquivos (ex.: o zip e um CSV extraído), em vez de contar os óbitos duas vezes |
| **Dimensões** | `drop_duplicates` na construção de `dim_uf` (as UFs aparecem nos dois Censos) |
| **Banco** | Chaves primárias compostas impedem combinações repetidas nos fatos |
| **Registro individual** | Não se aplica: depois da seleção de colunas, duas linhas idênticas representam **pessoas diferentes** com os mesmos atributos, não uma duplicata |

### 6.6 Otimização de volume: agregação, não amostragem

| Técnica | Efeito |
| --- | --- |
| Leitura em pedaços de 200 mil linhas | Processa arquivos maiores que a memória |
| Seleção de 6 colunas (`usecols`) | Reduz a memória cerca de 15 vezes |
| Filtro antes da agregação (mulheres + X85–Y09) | Mantém só uma fração pequena dos registros |
| Agregação por ano × UF × raça × faixa | De milhões de linhas para milhares |
| Leitura direta do `.zip` | Economiza GB de disco |

**Por que não amostrar:** com uma amostra, grupos pequenos (como as mulheres indígenas ou as UFs com poucos casos) teriam taxas muito instáveis ou desapareceriam. A agregação **preserva 100% dos casos** e ainda assim cabe com folga em 1 GB.

### 6.7 Regras de transformação do SIM

| Passo | Regra |
| --- | --- |
| 1 | `SEXO == "2"` (feminino) |
| 2 | `CAUSABAS` de `X85` a `Y09` (agressões, CID-10) |
| 3 | Ano = 4 últimos dígitos de `DTOBITO` |
| 4 | UF = 2 primeiros dígitos de `CODMUNRES`, entre as 27 válidas |
| 5 | `RACACOR` 1–5 → nome da raça; demais → `Ignorado` |
| 6 | `IDADE`: unidades menores que 1 ano (códigos 1, 2, 3) → 0 anos; `4xx` → xx anos; `5xx` → 100 + xx anos |
| 7 | Faixa etária: 0-14, 15-24, 25-34, 35-44, 45-59, 60+ |
| 8 | Agregação por ano × UF × raça/cor × faixa etária |

### 6.8 Regras de transformação do IBGE

1. Usa só as **idades simples** (descarta subtotais como "0 a 4 anos" e os meses).
2. **Valida** se a soma das idades simples é igual ao total oficial, por ano, UF e raça.
3. Agrupa nas mesmas 6 faixas etárias do SIM.
4. **Estima a população de 2010 a 2025** (RN-08).
5. **Confere** se a estimativa é igual ao Censo nos anos censitários.

---

## 7. Etapa 4: Modelagem e armazenamento

### 7.1 Justificativa da escolha do banco (relacional × não relacional)

| Critério | Relacional (PostgreSQL) | Não relacional (ex.: OpenSearch) |
| --- | --- | --- |
| Natureza dos dados finais | ✅ Tabulares, esquema fixo | Melhor para documentos, textos e logs |
| Padrão de consulta do dashboard | ✅ Agregações (`SUM`, `GROUP BY`) e junções fato × dimensão | Otimizado para busca textual |
| Integridade | ✅ Chaves primárias e estrangeiras garantem a Veracidade | Integridade fica a cargo da aplicação |
| Volume final | ✅ Poucos MB, cabe no plano gratuito | Excesso de recursos para o volume |
| Ferramentas | ✅ SQL padrão, integração direta com pandas e Streamlit | Exigiria outra linguagem de consulta |

**Decisão:** PostgreSQL com **modelo estrela**. O guia trata o banco não relacional (OpenSearch) como **opcional**, e o projeto não tem dados textuais ou semiestruturados que justifiquem uma busca textual: o único dado semiestruturado (JSON do IBGE) é tabular depois de achatado.

### 7.2 Modelo estrela

```mermaid
erDiagram
    dim_uf ||--o{ fato_populacao : "uf_cod"
    dim_uf ||--o{ fato_obitos : "uf_cod"
    dim_raca ||--o{ fato_populacao : "raca_cor"
    dim_raca ||--o{ fato_obitos : "raca_cor"
    dim_faixa_etaria ||--o{ fato_populacao : "faixa_etaria"
    dim_faixa_etaria ||--o{ fato_obitos : "faixa_etaria"

    dim_uf {
        char uf_cod PK
        text uf_nome
        text regiao
    }
    dim_raca {
        text raca_cor PK
        text grupo
        text grupo3
    }
    dim_faixa_etaria {
        text faixa_etaria PK
        smallint ordem
    }
    fato_populacao {
        smallint ano PK
        char uf_cod PK
        text raca_cor PK
        text faixa_etaria PK
        integer populacao
        text fonte_pop
    }
    fato_obitos {
        smallint ano PK
        char uf_cod PK
        text raca_cor PK
        text faixa_etaria PK
        integer obitos
    }
```

**Granularidade dos fatos:** 1 linha = ano × UF × raça/cor × faixa etária. Os dois fatos compartilham as mesmas dimensões, então **numerador e denominador são filtrados pelo mesmo recorte**.

### 7.3 Respeito ao limite de armazenamento

- Os fatos têm na ordem de **milhares de linhas** (27 UFs × 6 raças × 6 faixas × anos).
- O `load.py` mostra o tamanho do banco ao final da carga (`pg_database_size`): **poucos MB**, menos de 1% do limite de 1 GB.

### 7.4 Dicionário de dados

**`dim_uf`** (27 linhas)

| Coluna | Tipo | Descrição | Exemplo |
| --- | --- | --- | --- |
| `uf_cod` | CHAR(2), PK | Código IBGE da UF | `29` |
| `uf_nome` | TEXT | Nome da UF | `Bahia` |
| `regiao` | TEXT | Grande região (1º dígito do código) | `Nordeste` |

**`dim_raca`** (6 linhas)

| Coluna | Tipo | Descrição | Valores |
| --- | --- | --- | --- |
| `raca_cor` | TEXT, PK | Categoria do IBGE/SIM | Branca, Preta, Amarela, Parda, Indígena, Ignorado |
| `grupo` | TEXT | Agrupamento padrão (IBGE/Atlas) | Negra, Não negra, Ignorado |
| `grupo3` | TEXT | Agrupamento com indígenas separadas | Negra, Indígena, Branca/Amarela, Ignorado |

**`dim_faixa_etaria`** (6 linhas)

| Coluna | Tipo | Descrição | Valores |
| --- | --- | --- | --- |
| `faixa_etaria` | TEXT, PK | Faixa etária | 0-14, 15-24, 25-34, 35-44, 45-59, 60+ |
| `ordem` | SMALLINT | Ordem de exibição | 1 a 6 |

**`fato_populacao`**

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `ano` | SMALLINT, PK | Ano de referência (2010–2025) |
| `uf_cod` | CHAR(2), PK, FK | UF |
| `raca_cor` | TEXT, PK, FK | Raça/cor (sem `Ignorado`) |
| `faixa_etaria` | TEXT, PK, FK | Faixa etária |
| `populacao` | INTEGER | População feminina residente (observada ou estimada) |
| `fonte_pop` | TEXT | `Censo`, `Interpolada` ou `Extrapolada` |

**`fato_obitos`**

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `ano` | SMALLINT, PK | Ano do óbito |
| `uf_cod` | CHAR(2), PK, FK | UF de residência da vítima |
| `raca_cor` | TEXT, PK, FK | Raça/cor (inclui `Ignorado`) |
| `faixa_etaria` | TEXT, PK, FK | Faixa etária |
| `obitos` | INTEGER | Óbitos de mulheres por agressão (X85–Y09) |

**`vw_taxas`** (view consumida pelo dashboard)

Junta a população com os óbitos **do mesmo ano, UF, raça e faixa** (`LEFT JOIN`: combinações sem óbito aparecem com `obitos = 0`). Inclui só os anos com óbitos carregados.

| Coluna | Origem |
| --- | --- |
| `ano`, `uf_cod`, `raca_cor`, `faixa_etaria`, `populacao`, `fonte_pop` | `fato_populacao` |
| `uf_nome`, `regiao` | `dim_uf` |
| `grupo`, `grupo3` | `dim_raca` |
| `faixa_ordem` | `dim_faixa_etaria` |
| `obitos` | `fato_obitos` (`COALESCE` para 0) |

---

## 8. Etapa 5: Regras de negócio e métricas interseccionais

### 8.1 Regras numeradas

| Código | Regra | Lógica | Implementação |
| --- | --- | --- | --- |
| **RN-01** | Recorte de gênero | Só óbitos com `SEXO = 2` (feminino) | `transform_sim.py` |
| **RN-02** | Homicídio de mulheres (aproximação de feminicídio) | Causa básica CID-10 de `X85` a `Y09` (agressões) | `transform_sim.py` |
| **RN-03** | Território de referência | UF de **residência** da vítima, coerente com a população residente | `transform_sim.py` |
| **RN-04** | Idade | Decodificação do campo `IDADE` do SIM para anos | `transform_sim.py` |
| **RN-05** | Faixas etárias | 0-14, 15-24, 25-34, 35-44, 45-59, 60+, iguais no SIM e no IBGE | `transform_sim.py`, `transform_ibge.py` |
| **RN-06** | Agrupamentos raciais | Negra = preta + parda; Não negra = branca + amarela + indígena; alternativa com indígenas separadas | `load.py` (`dim_raca`) |
| **RN-07** | Raça ignorada | Mantida no fato como `Ignorado`, fora das taxas; quantidade monitorada | `transform_sim.py`, `valida_carga.py` |
| **RN-08** | População anual | Interpolação geométrica entre os Censos 2010 e 2022 | `transform_ibge.py` |
| **RN-09** | Taxa por 100 mil | Óbitos ÷ população × 100.000 | `app.py`, `calcula_taxas.py` |
| **RN-10** | Taxa em vários anos | Soma dos óbitos ÷ soma das populações = média anual ponderada | `app.py` |
| **RN-11** | Razão de taxas | Taxa do grupo ÷ taxa do grupo de referência | `app.py` |
| **RN-12** | Participação das negras | Óbitos de mulheres negras ÷ total de óbitos | `app.py` |
| **RN-13** | Alerta de números pequenos | Menos de 20 óbitos de indígenas no filtro → aviso de taxa instável | `app.py` |
| **RN-14** | Consistência | Nenhum óbito sem população; nenhuma combinação com mais óbitos que população | `valida_carga.py` |

### 8.2 Fórmulas

**Taxa (RN-09 e RN-10)**

$$
\text{Taxa}_{g} = \frac{\sum \text{óbitos}_{g}}{\sum \text{população}_{g}} \times 100\,000
$$

**Razão de taxas (RN-11)**

$$
\text{Razão}_{g} = \frac{\text{Taxa}_{g}}{\text{Taxa}_{\text{referência}}}
$$

Razão = 1 indica paridade (linha pontilhada nos gráficos). Razão = 1,7 indica risco 70% maior que o do grupo de referência.

**População anual (RN-08)**

Usar a população de um único Censo para todos os anos gera **viés**. Entre 2010 e 2022, a população autodeclarada preta e parda cresceu e a branca diminuiu. Com a população fixa de 2022, os anos antigos teriam a taxa de mulheres negras **subestimada**, a de não negras **superestimada** e a razão **artificialmente menor**, dando a falsa impressão de que a desigualdade cresceu. Por isso, para cada combinação de UF × raça × faixa:

$$
P(t) = P_{2010} \times \left(\frac{P_{2022}}{P_{2010}}\right)^{\frac{t-2010}{12}}
$$

| Anos | `fonte_pop` |
| --- | --- |
| 2010 e 2022 | `Censo` |
| 2011 a 2021 | `Interpolada` |
| 2023 a 2025 | `Extrapolada` (tendência 2010–2022) |

Se uma das pontas for zero, usa-se interpolação linear, nunca negativa. O `calcula_taxas.py` mostra lado a lado a razão com a população anual (`razao`) e com a população fixa de 2022 (`razao_pop_fixa_2022`), deixando visível o viés corrigido.

### 8.3 Agrupamentos de raça/cor

| Agrupamento | Categorias | Referência da razão | Uso |
| --- | --- | --- | --- |
| **Negra × Não negra** (padrão) | Negra = preta + parda · Não negra = branca + amarela + indígena | Não negra | Comparabilidade com IBGE e *Atlas da Violência* |
| **Negra × Indígena × Branca/Amarela** | Indígenas separadas | Branca/Amarela | Evita esconder as indígenas no grupo de referência |
| **5 categorias (IBGE)** | Branca, Preta, Parda, Amarela, Indígena | Branca | Análise detalhada |

**Mulheres indígenas:** no padrão do Atlas, as indígenas entram no grupo "não negra", junto com o grupo de referência, o que dilui a vulnerabilidade de um grupo muito exposto. Por isso há um agrupamento de 3 categorias e um KPI próprio, com aviso de números pequenos (RN-13). Para manter a coerência, os dois lados da conta usam o quesito **cor ou raça**: o SIM registra a cor/raça, e a tabela 9606 do Censo também se baseia nela.

### 8.4 Dimensões da análise interseccional

| Dimensão | Como entra |
| --- | --- |
| **Gênero** | Recorte feminino (RN-01): o fenômeno analisado é a violência letal contra mulheres |
| **Raça/cor** | 3 agrupamentos (RN-06), taxas e razões |
| **Idade** | 6 faixas (RN-05) e drill-down |
| **Território** | Região → UF (RN-03) e drill-down |
| **Tempo** | Série anual com denominador corrigido (RN-08) |

### 8.5 Gênero como recorte do estudo, e não como filtro

O painel **não tem filtro de sexo**, por uma decisão de escopo:

1. **O objeto do estudo é o feminicídio.** Pela lei, feminicídio é o homicídio contra a mulher "por razões da condição de sexo feminino" (Código Penal, art. 121, § 2º, VI, incluído pela Lei nº 13.104/2015). Incluir homens mudaria o objeto para homicídios em geral.
2. **A pergunta interseccional é "quais mulheres morrem mais?".** O gênero já está fixado no recorte (RN-01), e o cruzamento acontece **dentro do grupo de mulheres**: raça/cor × faixa etária × território × tempo. É a mesma abordagem do *Atlas da Violência*, que compara mulheres negras e não negras.
3. **Os homens dominariam os números.** Em 2023, as mulheres foram 3.903 dos 45.747 homicídios do país (cerca de 8,5%). Num mesmo gráfico, a escala dos homicídios masculinos esconderia os padrões que o painel quer mostrar.
4. **Minimização de dados (LGPD).** Ler só o necessário para a finalidade: o filtro `SEXO = 2` acontece logo na leitura do SIM.

---

## 9. Etapa 6: Dashboard dinâmico

Desenvolvido em **Streamlit + Plotly**, publicado no Streamlit Community Cloud e alimentado pela view `vw_taxas`.

### 9.1 KPIs (mínimo exigido: 4)

| # | KPI | Fórmula | Regra |
| --- | --- | --- | --- |
| 1 | **Taxa de mulheres negras** (por 100 mil) | Óbitos de negras ÷ população negra × 100 mil | RN-09/10 |
| 2 | **Taxa de mulheres não negras** (por 100 mil) | Óbitos de não negras ÷ população não negra × 100 mil | RN-09/10 |
| 3 | **Razão negra / não negra** | KPI 1 ÷ KPI 2 | RN-11 |
| 4 | **Taxa de mulheres indígenas** (por 100 mil), com alerta de instabilidade | Óbitos de indígenas ÷ população indígena × 100 mil | RN-09/13 |
| 5 | **Óbitos no filtro** e **% de mulheres negras** | Soma dos óbitos; óbitos de negras ÷ total | RN-12 |

Todos os KPIs são recalculados a cada mudança de filtro.

### 9.2 Alteração dinâmica dos fluxos de visualização

| Recurso exigido | Implementação |
| --- | --- |
| **Filtros dinâmicos cruzados** | Ano, Região, Estado (UF), Faixa etária e Raça/cor, combináveis entre si |
| **Filtro em cascata** | A lista de UFs se ajusta às regiões escolhidas |
| **Seletor de métrica** | Taxa por 100 mil · Óbitos (contagem) · Razão vs. grupo de referência |
| **Seletor de agrupamento** | Negra × Não negra · Negra × Indígena × Branca/Amarela · 5 categorias |
| **Drill-down / detalhamento por segmento** | O eixo do gráfico de detalhamento alterna entre Região → UF → Faixa etária |
| **Série histórica** | Evolução anual da métrica escolhida, com linha de paridade na razão |
| **Transparência** | Tabela de dados agregados e rodapé com definições e limitações |

O filtro de **Sexo** não se aplica: o gênero é o recorte do estudo, e todos os indicadores se referem a mulheres (RN-01). A justificativa está na [Seção 8.5](#85-gênero-como-recorte-do-estudo-e-não-como-filtro).

### 9.3 Decisões de implementação

- **Ano padrão = mais recente disponível** (nada fixo no código).
- **Cache** de dados por 1 hora e uma única conexão (`pool_size=1`): compatível com o limite de 20 conexões do plano gratuito.
- **Tratamento de vazios:** filtros sem dados mostram um aviso em vez de erro.
- **Compatibilidade:** se o banco estiver num esquema antigo (sem `grupo3`), a opção correspondente é escondida, em vez de quebrar o painel.
- **Dois ambientes:** lê o `.env` localmente e o `st.secrets` no Streamlit Cloud.

---

## 10. Infraestrutura como código e segurança

### 10.1 Por que Terraform

| Propriedade | Significado |
| --- | --- |
| **Reprodutível** | Qualquer integrante recria o mesmo banco com um comando |
| **Versionada** | A infraestrutura fica no histórico do Git |
| **Revisável** | O `terraform plan` mostra o que vai mudar antes de mudar |
| **Declarativa** | Descreve o estado desejado; o Terraform calcula as ações |
| **Descartável** | O `terraform destroy` remove tudo de forma limpa |

### 10.2 Arquivos (`/terraform`)

| Arquivo | Conteúdo |
| --- | --- |
| `main.tf` | Provider Aiven e o recurso `aiven_pg` (serviço PostgreSQL) |
| `variables.tf` | Token da API, projeto, nome do serviço, nuvem, plano, proteção contra exclusão |
| `outputs.tf` | Host, porta, usuário e senha (marcada como `sensitive`) |
| `.terraform.lock.hcl` | Versão travada do provider (**versionado**) |

```bash
cd terraform
terraform init      # baixa o provider da Aiven
terraform plan      # mostra o que será criado
terraform apply     # cria o PostgreSQL na Aiven
terraform output    # dados de conexão (a senha aparece como <sensitive>)
```

### 10.3 Aiven: limites do plano gratuito e como o projeto responde

| Limite | Resposta do projeto |
| --- | --- |
| 1 GB de armazenamento | Agregação no ETL: banco com poucos MB |
| Máximo de 20 conexões | Dashboard com `pool_size=1`, `max_overflow=0` e cache |
| Desligamento por inatividade | Religar o serviço no console antes das demonstrações |
| Sem escolha de região | O cache do dashboard compensa a latência |
| Conexão criptografada | `DB_SSLMODE=require` |

### 10.4 Segurança da informação

| Item | Onde fica | Versionado? |
| --- | --- | --- |
| Credenciais do banco (local) | `.env` na raiz | ❌ (`.gitignore`) |
| Modelo de configuração | `.env.example` | ✅ (sem valores reais) |
| Credenciais no deploy | *Secrets* do Streamlit Cloud | ❌ |
| Token da Aiven | Variável `TF_VAR_aiven_api_token` ou `terraform.tfvars` | ❌ |
| Estado do Terraform (**guarda a senha em texto puro**) | `terraform/terraform.tfstate` | ❌ |
| Dados brutos | `data/` (regeráveis pelos scripts) | ❌ |
| Conexão com o banco | `sslmode=require` na Aiven | — |

O atributo `sensitive` do Terraform só esconde a senha da tela. Por isso o `tfstate` **nunca** vai para o repositório.

---

## 11. Qualidade dos dados (Veracidade)

### 11.1 Validações no ETL

| Etapa | Validação |
| --- | --- |
| `extract_sim.py` | O arquivo baixado precisa ser um zip válido |
| `inspect_sim.py` | Presença das 6 colunas; um único ano por arquivo; distribuição de raça/cor |
| `transform_ibge.py` | Soma das idades = total oficial; 2010 e 2022 presentes; estimativa = Censo nos anos censitários |
| `transform_sim.py` | Descartes contados (data, UF, idade); bloqueio de ano duplicado |
| `load.py` | Carga numa única transação (tudo ou nada) |

### 11.2 Testes pós-carga (`valida_carga.py`)

| # | Teste | Resultado esperado |
| --- | --- | --- |
| 1 | Óbitos na tabela fato × na view, por ano | Diferença = óbitos `Ignorado` |
| 2 | Óbitos sem população correspondente | **0** |
| 3 | Combinações com mais óbitos que população | **0** |
| 4 | Combinações sem óbito e pequenas (1 a 4), por ano | Informativo |
| 5 | População feminina de 2022 nas 5 raças | 104.543.549 |
| 6 | População por ano e origem | Variação suave; 2010 e 2022 como `Censo` |

### 11.3 Validação externa

As taxas devem ficar **próximas** às do *Atlas da Violência* (2023: negras 4,3; não negras 2,5 por 100 mil). Diferenças pequenas são esperadas:

| Aspecto | Este projeto | Atlas da Violência |
| --- | --- | --- |
| CID-10 | X85–Y09 | X85–Y09 **+ Y35–Y36** (intervenção legal) |
| População | Censos 2010/2022 interpolados | PNAD Contínua |
| Óbitos sem idade | Excluídos | Tratamento próprio |

---

## 12. Guia de reprodução (Deployment Guide)

### 12.1 Pré-requisitos

- Python 3.10+ e Git
- Conta na Aiven e [Terraform](https://developer.hashicorp.com/terraform/install)
- Para testes locais (opcional): PostgreSQL instalado

### 12.2 Instalação

```bash
git clone <url-do-repositorio>
cd <pasta-do-repositorio>

python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
```

> No Windows, se o PowerShell bloquear a ativação:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`

### 12.3 Provisionar o banco na Aiven (Terraform)

```bash
# Token da Aiven só nesta sessão do terminal
#   PowerShell:   $env:TF_VAR_aiven_api_token = "seu_token"
#   Linux/macOS:  export TF_VAR_aiven_api_token="seu_token"

cd terraform
terraform init
terraform plan
terraform apply
terraform output
terraform output -raw db_password
cd ..
```

Exemplo de `terraform/terraform.tfvars` (**não versionado**):

```hcl
aiven_project          = "nome-do-projeto"
service_name           = "pg-feminicidio"
cloud_name             = "<nuvem disponível no plano gratuito>"
plan                   = "<nome do plano gratuito>"
termination_protection = false
```

### 12.4 Configurar o `.env`

```bash
copy .env.example .env      # Windows
cp .env.example .env        # Linux / macOS
```

| Variável | Aiven | PostgreSQL local (opcional) |
| --- | --- | --- |
| `DB_HOST` | saída `db_host` | `localhost` |
| `DB_PORT` | saída `db_port` | `5432` |
| `DB_NAME` | `defaultdb` | `feminicidio` |
| `DB_USER` | saída `db_user` | `postgres` |
| `DB_PASSWORD` | `terraform output -raw db_password` | senha local |
| `DB_SSLMODE` | `require` | `disable` |

### 12.5 Executar o pipeline

```bash
# Extração
python etl/extract_sidra.py
python etl/extract_sim.py            # teste rápido: python etl/extract_sim.py 2023 2024

# Exploração (opcional)
python etl/inspect_sim.py

# Transformação
python etl/transform_ibge.py
python etl/transform_sim.py
python etl/calcula_taxas.py          # opcional: confere taxas e o viés corrigido

# Carga e validação
python etl/load.py
python etl/valida_carga.py

# Dashboard local
streamlit run dashboard/app.py       # http://localhost:8501
```

| Passo | Saída esperada |
| --- | --- |
| `extract_sidra.py` | Linhas de **2010** e de **2022** |
| `transform_ibge.py` | "Maior diferença… 0" e tabela de 2010 a 2025 |
| `transform_sim.py` | Um ano por arquivo; descartes contados |
| `load.py` | 5 tabelas carregadas; tamanho do banco em MB |
| `valida_carga.py` | Checks 2 e 3 = 0 |

### 12.6 Publicar no Streamlit Community Cloud

1. Em [share.streamlit.io](https://share.streamlit.io), crie um app apontando para o repositório.
2. **Main file path:** `dashboard/app.py`
3. Em **Settings → Secrets**:

```toml
DB_HOST = "<host da Aiven>"
DB_PORT = "<porta>"
DB_NAME = "defaultdb"
DB_USER = "<usuário>"
DB_PASSWORD = "<senha>"
DB_SSLMODE = "require"
```

> Se o banco for recriado (`destroy` + `apply`), host e senha mudam: atualize o `.env` **e** os *Secrets*, e rode o `load.py` de novo.

### 12.7 Teste de reprodutibilidade do zero

Checklist executado antes da entrega, num clone limpo:

- [X] `git clone` numa pasta nova e criação de uma `venv` nova
- [X] `pip install -r requirements.txt` sem erros
- [X] `terraform init` → `plan` → `apply` cria o serviço
- [X] `.env` preenchido só a partir do `terraform output`
- [X] Pipeline completo (12.5) sem erros
- [X] `valida_carga.py` com os checks 2 e 3 = 0
- [X] Dashboard local e online abrindo com dados
- [X] `git status` sem `.env`, `venv/`, `data/` ou `tfstate`

### 12.8 Encerramento

```bash
cd terraform
terraform destroy      # exige termination_protection = false
```

### 12.9 Problemas comuns

| Erro | Causa | Solução |
| --- | --- | --- |
| `KeyError: 'DB_USER'` | `.env` não encontrado | O `.env` precisa estar na raiz |
| `password authentication failed` | Senha incorreta | Corrija o `.env` |
| `server does not support SSL` | `require` no banco local | `DB_SSLMODE=disable` |
| `SSL connection is required` | `disable` na Aiven | `DB_SSLMODE=require` |
| Timeout / host não encontrado | Serviço da Aiven desligado | Religar no console |
| `ModuleNotFoundError: sim_io` | Arquivo fora de `etl/` | Coloque o `sim_io.py` em `etl/` |
| `FileNotFoundError ... parquet` | Etapas fora de ordem | Rode os transforms antes do `load.py` |
| "não tem os anos [2010]" | `ibge_raw.json` antigo | Rode `extract_sidra.py` de novo |
| "o ano X aparece em A e em B" | Dois arquivos do mesmo ano | Deixe só um por ano em `data/sim/` |

---

## 13. Estrutura do repositório

```
├── dashboard/
│   └── app.py                 # Dashboard Streamlit
├── etl/
│   ├── sim_io.py              # Leitura compartilhada do SIM (.zip/.csv, em pedaços)
│   ├── extract_sim.py         # E: download do SIM (OpenDataSUS)
│   ├── extract_sidra.py       # E: população do IBGE (Censos 2010 e 2022)
│   ├── inspect_sim.py         # Exploração e diagnóstico do SIM
│   ├── transform_ibge.py      # T: população anual por UF × raça × faixa
│   ├── transform_sim.py       # T: óbitos agregados por ano × UF × raça × faixa
│   ├── calcula_taxas.py       # Conferência das regras de negócio
│   ├── load.py                # L: modelo estrela + view no PostgreSQL
│   └── valida_carga.py        # Testes de qualidade pós-carga
├── terraform/
│   ├── main.tf                # Provider e serviço PostgreSQL na Aiven
│   ├── variables.tf           # Variáveis de entrada
│   ├── outputs.tf             # Dados de conexão
│   └── .terraform.lock.hcl    # Versão travada do provider
├── data/                      # (gerado, não versionado) camadas bronze e prata
├── .env.example               # Modelo de configuração
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 14. Limitações

| Limitação | Impacto | Mitigação |
| --- | --- | --- |
| **Homicídio de mulheres ≠ feminicídio:** o SIM não registra a motivação | Inclui homicídios sem motivação de gênero | Aproximação usada na literatura; explicitada no painel |
| **Raça/cor informada por terceiros** no SIM | Possível erro de classificação, sobretudo subcontagem de indígenas | Quesito cor/raça nos dois lados; aviso no painel |
| **Raça/cor ignorada** | Óbitos fora das taxas, que podem estar subestimadas | Contagem monitorada |
| **População estimada** entre e após os Censos | Erro de estimativa, maior após 2022 | Origem marcada em `fonte_pop` |
| **Taxas brutas**, sem padronização por idade | Diferenças de estrutura etária entre grupos | Drill-down por faixa etária |
| **Números pequenos** (indígenas, UFs pequenas) | Taxas instáveis | Aviso automático (RN-13) |
| **Óbitos com causa mal definida** | Taxas oficiais subestimam o fenômeno | Citado como limitação |
| **SINESP não integrado** | Sem comparação com o registro policial de feminicídio | Previsto em trabalhos futuros |

---

## 15. Trabalhos futuros

| Melhoria | Benefício |
| --- | --- |
| **Integração do SINESP** (feminicídios registrados por UF) | Comparar o registro policial com o de saúde e medir quanto das mortes de mulheres é tipificado como feminicídio |
| **Local de ocorrência** (`LOCOCOR` = domicílio) | Indicador clássico para aproximar feminicídio |
| **Taxa padronizada por idade** | Remove o efeito da estrutura etária na comparação entre grupos |
| **KPI de qualidade:** % de raça/cor ignorada | Veracidade visível no painel |
| **Mapa por UF** | Leitura territorial imediata |
| **Ingestão agendada** (GitHub Actions) | Velocidade: atualização automática |
| **Intervalos de confiança** (Poisson) | Incerteza explícita em taxas com poucos casos |


## 16. Referências

- CERQUEIRA, D.; BUENO, S. (coord.). **Atlas da Violência 2025**. Brasília: Ipea; São Paulo: FBSP, 2025. Disponível em: https://forumseguranca.org.br/wp-content/uploads/2025/05/atlas-violencia-2025.pdf
- BRASIL. Ministério da Saúde. **Sistema de Informações sobre Mortalidade (SIM)**: Mortalidade Geral. OpenDataSUS. Disponível em: https://dadosabertos.saude.gov.br/dataset/sim
- BRASIL. Ministério da Justiça e Segurança Pública. **Ocorrências Criminais – Sinesp**. Disponível em: https://dados.mj.gov.br/dataset/sistema-nacional-de-estatisticas-de-seguranca-publica
- BRASIL. Ministério da Justiça e Segurança Pública. **Mapa da Segurança Pública 2024 (ano-base 2023)**. Brasília: MJSP, 2024.
- IBGE. **Censo Demográfico 2010 e 2022**: tabela 9606, população residente por cor ou raça, segundo o sexo e a idade. SIDRA. Disponível em: https://sidra.ibge.gov.br/tabela/9606
- IBGE. **Censo Demográfico 2022: identificação étnico-racial da população, por sexo e idade**. Rio de Janeiro: IBGE, 2023.
- BRASIL. **Lei nº 13.104, de 9 de março de 2015** (Lei do Feminicídio).
- BRASIL. **Lei nº 13.709, de 14 de agosto de 2018** (Lei Geral de Proteção de Dados Pessoais – LGPD).
- BRASIL. **Lei nº 12.527, de 18 de novembro de 2011** (Lei de Acesso à Informação).
- BRASIL. **Decreto nº 8.777, de 11 de maio de 2016** (Política de Dados Abertos do Poder Executivo federal).
- ORGANIZAÇÃO MUNDIAL DA SAÚDE. **CID-10**: capítulo XX, categorias X85–Y09 (agressões).
- AIVEN. **Aiven for PostgreSQL – Plans & Pricing**. Disponível em: https://aiven.io/pricing/postgresql
- HASHICORP. **Terraform Documentation**. Disponível em: https://developer.hashicorp.com/terraform/docs
- AIVEN. **Aiven Terraform Provider**. Disponível em: https://registry.terraform.io/providers/aiven/aiven/latest/docs
- STREAMLIT. **Streamlit Documentation**. Disponível em: https://docs.streamlit.io

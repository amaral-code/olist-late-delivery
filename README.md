# Olist: what a late delivery costs

**Should Olist pay for faster freight?** The logistics lead decides which states get a new delivery date or a faster carrier. The metric that moves is the review score.

[**Open the dashboard**](https://amaral-code.github.io/olist-late-delivery/) · [One-page report](docs/report.md) · [Decisions and limits](docs/decisions.md) · [Resumo em português](#resumo-em-português)

[![CI](https://github.com/amaral-code/olist-late-delivery/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/olist-late-delivery/actions/workflows/ci.yml)

![Dashboard: the score falls with each day after the promised date](docs/images/dashboard.png)

## Executive summary

1. **A late order loses 1.98 stars** (95% interval 1.93 to 2.03), after controlling for state, month, category, price, freight, distance and weight. Olist was late in 6,534 of 96,470 orders (6.8%). From 1 to 6 days late, each day costs about 0.38 star; after that the score is already at the floor.
2. **Speed alone buys little.** When the promise is kept, one day less in transit adds 0.026 star. Even ten days faster would add only 0.26.
3. **The repeat purchase is not where the money is.** Only 1.86% of on-time customers buy again in 180 days, against 1.32% of late ones, and the gap is not significant after controls. In the worst case of the interval, all the late orders of two years lost R$ 7,682 in repeat sales, out of R$ 13.2 million sold.

**Recommendation:** do not buy faster freight across the board. Set the delivery date by route in Ceará, Rio de Janeiro, Bahia and Espírito Santo. In a week-by-week simulation the promise there grows 4.9 days, the late rate falls from 12.6% to 8.3%, and 749 late orders are avoided (12% of all delays in the country). Run it as a test, because this data cannot show how many customers give up when they see a longer date.

One more thing to fix: 70% of late customers answered the survey **before** the parcel arrived. The survey is sent about two days after the promised date, delivered or not. Those customers give 1.66 on average; late customers who answered with the parcel in hand give 3.72.

## How it works

```
Kaggle (9 CSV files) → dbt on DuckDB: staging → intermediate → marts → Python: effect, repurchase, promise → web dashboard
                                                                                                          → Power BI project
```

| Folder | What is there |
|---|---|
| `extract/` | Download without login, with the expected size of each file |
| `warehouse/` | dbt project: `fct_orders`, `fct_order_items`, `dim_customer`, `dim_seller`, `dim_product`, `dim_date`, and 34 data tests |
| `analysis/` | Effect of delay (three estimates), repeat purchase in R$, route-based dates simulated in time order |
| `dashboard/` | Static page published on GitHub Pages; reads one JSON file |
| `powerbi/` | Power BI project as text (PBIP): model, 11 measures, three pages, and the tables it reads |
| `results/` | Every number quoted here |

## Run it

Python 3.13. The download is 45 MB and everything takes about one minute.

```
pip install -r requirements.txt
python run.py
pytest
```

To see the dashboard locally: `python -m http.server -d dashboard`. The Power BI project opens with `powerbi/Olist Deliveries.pbip`.

## How the effect was measured

| Estimate | Stars lost when late |
|---|---|
| Raw difference | 2.02 |
| Regression with controls, errors clustered by seller | 1.98 |
| Orders of the same state, month, distance band and price band | 1.94 |

The three agree. A hidden cause would need to multiply by 15 both the chance of delay and the chance of one star to explain the result away (E-value 15.5). It is still observational data, not an experiment.

## Limits

- The data stops in August 2018 and covers one marketplace. Treat the method as current, not the rates.
- There is no NPS in the data. The one-star share is used in its place.
- Repeat purchase only sees orders inside Olist. A customer who went to a competitor looks the same as one who needed nothing.
- The simulation assumes the parcel takes the same time under a different promise.
- The dataset has no freight cost by speed, so the price of a faster carrier could not be compared.

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), version 2, published by Olist under CC BY-NC-SA 4.0, extracted on 2026-12-22. The tables in `powerbi/data/` and `results/` derive from it and keep the same license. The code is MIT. Column by column: [data dictionary](docs/data-dictionary.md).

## Resumo em português

**Pergunta:** a Olist deve pagar por frete mais rápido?

- Um pedido atrasado perde 1,98 estrela, já descontando estado, mês, categoria, preço, frete, distância e peso. Entre 1 e 6 dias, cada dia de atraso custa cerca de 0,38 estrela.
- Entregar mais rápido, quando o prazo já é cumprido, quase não muda a nota: 0,026 estrela por dia.
- A recompra é tão baixa (1,86% em 180 dias) que o atraso custa no máximo R$ 7,7 mil em vendas repetidas, em dois anos.

**Recomendação:** ajustar o prazo prometido por rota no Ceará, no Rio de Janeiro, na Bahia e no Espírito Santo. Na simulação, o prazo sobe 4,9 dias, o atraso cai de 12,6% para 8,3% e 749 atrasos são evitados. E enviar a pesquisa só depois da entrega: 70% dos clientes com atraso respondem antes de o produto chegar.

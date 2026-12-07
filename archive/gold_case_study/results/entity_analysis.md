# Which organizations and people are loud on big gold days?

Entities from GDELT's V2Organizations / V2Persons columns (lower case, one count per article). Screened: 830 entities mentioned in at least 100 articles per trading day on average, plus the named hypotheses below. Same attention measure and permutation test as `theme_analysis.md`.

## Loudest entities on big UP days

Entities with p < 0.01: **6**; random sets of ordinary days give about 8 by luck.

| entity                 | loud on shock days   | loud on ordinary days   |   p_value |
|:-----------------------|:---------------------|:------------------------|----------:|
| org:army russian       | 23%                  | 6%                      |     0.01  |
| org:astrazeneca        | 23%                  | 5%                      |     0.005 |
| org:bloomberg          | 23%                  | 4%                      |     0.002 |
| person:luke bryan      | 23%                  | 4%                      |     0.004 |
| person:miranda lambert | 23%                  | 5%                      |     0.006 |
| person:europe asia     | 18%                  | 5%                      |     0.01  |

## Loudest entities on big DOWN days

Entities with p < 0.01: **5**; random sets of ordinary days give about 8 by luck.

| entity                    | loud on shock days   | loud on ordinary days   |   p_value |
|:--------------------------|:---------------------|:------------------------|----------:|
| person:scott bessent      | 40%                  | 7%                      |     0.006 |
| org:red bull              | 26%                  | 7%                      |     0.007 |
| person:nikki haley        | 26%                  | 6%                      |     0.008 |
| person:volodymyr zelensky | 26%                  | 7%                      |     0.009 |
| org:dow jones             | 21%                  | 3%                      |     0.004 |

## Named hypotheses

Is the entity loud (attention > 2 sd) on big up / down days more often than on ordinary days? And when its coverage spikes, what does GLD do that day and over the next 20 trading days? Baseline: same day +0.06%, next 20 days +1.19%.

| group               | entity                    |   articles/day | loud on up days   |   p (up) | loud on down days   |   p (down) | loud on ordinary days   |   spike days |   GLD same day % |   next 20 days % |
|:--------------------|:--------------------------|---------------:|:------------------|---------:|:--------------------|-----------:|:------------------------|-------------:|-----------------:|-----------------:|
| big tech            | org:nvidia                |            582 | 0%                |    1     | 0%                  |      1     | 7%                      |           86 |            0.053 |            0.996 |
| big tech            | org:microsoft             |           1346 | 5%                |    0.739 | 16%                 |      0.09  | 6%                      |           83 |           -0.103 |            0.707 |
| big tech            | org:google                |           2713 | 9%                |    0.365 | 5%                  |      0.675 | 6%                      |           79 |            0.074 |            1.155 |
| big tech            | person:jensen huang       |             62 | 0%                |    1     | 5%                  |      0.698 | 6%                      |           75 |           -0.01  |            1.074 |
| big tech            | person:elon musk          |           1072 | 14%               |    0.181 | 11%                 |      0.317 | 6%                      |           91 |            0.079 |            1.009 |
| Fed                 | org:federal reserve       |           1185 | 5%                |    0.628 | 16%                 |      0.051 | 4%                      |           78 |           -0.32  |            2.57  |
| Fed                 | person:jerome powell      |            400 | 0%                |    1     | 16%                 |      0.082 | 5%                      |           91 |           -0.224 |            1.891 |
| Fed                 | person:kevin warsh        |             44 | 27%               |    0.018 | 20%                 |      0.096 | 6%                      |           44 |            0.058 |            0.345 |
| Fed                 | person:kevin hassett      |             20 | 0%                |    1     | 12%                 |      0.115 | 5%                      |           42 |           -0.356 |            3.341 |
| Fed                 | person:christopher waller |             23 | 9%                |    0.372 | 11%                 |      0.305 | 6%                      |           84 |           -0.146 |            2.326 |
| Trump / White House | person:donald trump       |           8509 | 0%                |    1     | 5%                  |      0.608 | 5%                      |           72 |           -0.035 |            0.756 |
| Trump / White House | org:white house           |           5931 | 5%                |    0.68  | 5%                  |      0.627 | 5%                      |           69 |            0.117 |            1.097 |
| Trump / White House | person:scott bessent      |            159 | 17%               |    0.125 | 40%                 |      0.003 | 7%                      |           56 |            0.017 |            1.461 |
| other central banks | org:european central bank |            303 | 9%                |    0.365 | 5%                  |      0.652 | 5%                      |           81 |           -0.013 |            0.905 |
| war parties         | person:vladimir putin     |           4037 | 5%                |    0.815 | 11%                 |      0.435 | 7%                      |          110 |            0.019 |            1.869 |
| war parties         | person:volodymyr zelensky |            393 | 5%                |    0.769 | 26%                 |      0.005 | 7%                      |          108 |           -0.132 |            3.42  |
| war parties         | person:benjamin netanyahu |           1293 | 18%               |    0.051 | 0%                  |      1     | 7%                      |           96 |            0.133 |            1.126 |

![entity_shock_days](figures/entity_shock_days.png)


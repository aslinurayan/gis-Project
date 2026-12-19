# Global Moran's I (n = 343)

| variable | weights | I | expected_I | z_norm | p_norm | z_sim | p_sim |
|---|---|---|---|---|---|---|---|
| log(unit_tl_m2) | kNN k=5, row-standardised | 0.680 | -0.003 | 21.535 | 0.0000 | 21.813 | 0.0010 |
| unit_tl_m2 | kNN k=5, row-standardised | 0.480 | -0.003 | 15.236 | 0.0000 | 15.775 | 0.0010 |
| log(unit_tl_m2) | kNN k=8, row-standardised | 0.675 | -0.003 | 27.043 | 0.0000 | 26.661 | 0.0010 |
| unit_tl_m2 | kNN k=8, row-standardised | 0.459 | -0.003 | 18.446 | 0.0000 | 19.695 | 0.0010 |
| log(unit_tl_m2) | kNN k=12, row-standardised | 0.670 | -0.003 | 33.261 | 0.0000 | 33.575 | 0.0010 |
| unit_tl_m2 | kNN k=12, row-standardised | 0.447 | -0.003 | 22.228 | 0.0000 | 22.238 | 0.0010 |

Moran's I = 0.675 against an expected -0.003 under spatial randomness (z = 26.66, pseudo p = 0.001, 999 permutations): significant positive (clustered) spatial autocorrelation. Listings with high (low) unit prices tend to be near other listings with high (low) unit prices, so location features are needed and random K-fold validation would be optimistic; this is why the models are validated with spatial block cross-validation.

LISA clusters (k = 8, p < 0.05): Not significant 186, High-High 87, Low-High 1, Low-Low 65, High-Low 4

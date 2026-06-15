# Test fixtures

Real API responses, saved once and committed, so transform tests run offline
and deterministically. To refresh:

    curl "https://api.jolpi.ca/ergast/f1/2024/16/results/" > jolpica_results_2024_16.json
    curl "https://api.openf1.org/v1/stints?session_key=9999" > openf1_stints_9999.json

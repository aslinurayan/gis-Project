"""
Data and feature pipeline (study area, listings, OSM and Earth Engine
features, feature grid, merged dataset and spatial statistics).

Each step is a small script that can be run on its own with
``python -m src.pipeline.<module>``. The outputs follow the data contract in
``docs/data_contract.md`` so that the modelling code and the web application
read them without manual changes.
"""

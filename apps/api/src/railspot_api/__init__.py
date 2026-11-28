"""RailSpot HTTP API.

The package exposes the platform capabilities over a versioned REST interface. Business rules
do not live here: future domain and prediction modules stay independent from FastAPI so that
they can be tested without a web server, a database or network access.
"""

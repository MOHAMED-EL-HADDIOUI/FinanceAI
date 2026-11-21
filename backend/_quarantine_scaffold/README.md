# Quarantined Incomplete Scaffolds (Commit 9b5ff2a)

Moved out of active ackend/app/ because pp/models/ and pp/services/ collide with pp/models.py and pp/services.py, the routers are unmounted, and imports reference uninstalled packages (e.g. Celery).

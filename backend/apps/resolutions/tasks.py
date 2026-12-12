from celery import shared_task


@shared_task
def close_due_resolutions():
    """W5: close resolutions whose voting window has ended; lapse circulars past WD3."""
    from .services import close_due_resolutions as run

    return run()

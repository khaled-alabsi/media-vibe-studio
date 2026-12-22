"""What one run holds open while it works: its context, its job's retry context, and the stores they carry (the run's record, an
attempt's log, the files as they were before an attempt). They stand above the data classes and the utilities they use, and
below every service, step and node that is handed them.
"""

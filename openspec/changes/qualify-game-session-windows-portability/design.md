# Design

Keep filesystem access as Path objects and normalize only displayed repository-relative values with Path.as_posix(). Shell/OpenCode carriers default to python3 and accept AIGGP_PYTHON. Windows tests choose installed Git Bash and pass native Python. Scene inventory uses one relative-path helper for report values.

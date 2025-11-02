#!/usr/bin/env python3
"""
Production версия запуска backend
Использует внешний IP для доступности извне
"""

import uvicorn

if __name__ == "__main__":
    # Запускаем на всех интерфейсах (0.0.0.0) чтобы был доступен по внешнему IP
    uvicorn.run(
        "main:app",
        host="0.0.0.0",  # Доступно со всех интерфейсов
        port=8000,
        reload=False,  # В production не нужен reload
        log_level="info"
    )


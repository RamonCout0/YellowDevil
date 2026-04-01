#!/usr/bin/env python3
"""
start.py  ·  Ponto de entrada — compatível com ShardCloud
O ShardCloud executa: python start.py
"""
import asyncio
import os
import sys
import logging

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s  %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)

sys.path.insert(0, os.path.dirname(__file__))

from yellow_devil import main
asyncio.run(main())

#!/bin/bash
set -e

rm -rf xv6 entrega.zip
cp -r xv6-trabajo xv6
cd xv6 && make clean && cd ..
zip -r entrega.zip autores.txt xv6
python3 asosysval_1.1.py entrega.zip

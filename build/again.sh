#!/bin/bash
# configure + iso art arda
b=$(dirname "$0"); bash $b/run.sh 20-configure $1 && bash $b/run.sh 30-iso $1

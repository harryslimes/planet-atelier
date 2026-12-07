#!/usr/bin/env python3
"""PlanetBench entry point: recipe track by default; open workspace is experimental."""
import argparse,sys
if __name__=='__main__':
 p=argparse.ArgumentParser(add_help=False);p.add_argument('--mode',choices=['workspace','recipes'],default='recipes');args,rest=p.parse_known_args();sys.argv=[sys.argv[0],*rest]
 if args.mode=='workspace':from workshop import main
 else:from run_detail import main
 main()

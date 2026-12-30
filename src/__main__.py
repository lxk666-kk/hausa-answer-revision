import argparse
from .archive import P, Path, audit

parser = argparse.ArgumentParser()
parser.add_argument('action',choices=['audit','experiment','serve','verify','test','decide'])
parser.add_argument('--source',type=Path,default=P.parent/'RxTrace')
parser.add_argument('--port',type=int,default=8765)
parser.add_argument('--file',type=Path)
args=parser.parse_args()
if args.action=='audit':
    audit(args.source.resolve())

elif args.action=='experiment':
    from .experiment import run
    run()
elif args.action=='verify':
    from .archive import RUNS,read
    from .report import verify
    verify(RUNS/read(RUNS/'latest.json'))
elif args.action=='test':
    import unittest
    suite=unittest.defaultTestLoader.discover('tests')
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
elif args.action=='serve':
    from .service import server
    with server(args.port) as srv:
        print(f'http://127.0.0.1:{args.port}/',flush=True)
        srv.serve_forever()
elif args.action=='decide':
    import json
    from .service import Study,read
    print(json.dumps(Study().predict(read(args.file or Path('examples/sample.json'))),ensure_ascii=False))

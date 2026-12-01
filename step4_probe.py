import sys, asyncio
sys.path.insert(0, '.')
from app.config.settings import get_settings
from app.brain.orchestrator import Orchestrator

async def main():
    o = Orchestrator(get_settings())
    await o.setup()
    r1 = o._lock.observe('MOON love you 3000')
    r2 = await o._tools.run('system_info', {}, agent=None)
    print('UNLOCK_R1=', repr(str(r1)[:120]))
    print('SYSTEM_INFO=', repr(str(r2)[:250]))
    ok = bool(r2) and 'linux' in str(r2).lower()
    print('STEP4_OK=', ok)
    assert ok, 'system_info did not contain linux'
    await o.teardown()

asyncio.run(main())

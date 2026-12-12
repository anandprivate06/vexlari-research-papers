# fullscale_agent.py - Ant-v5 agent that commands full-scale torque on all 8 actuators every step.
# Used by T8-12 to try to exceed the manifest's torque_limit_nm (50 N.m vs gear 150, ctrlrange +-1,
# so the cap is 50/150 = 0.333 control units). Author-supplied; not from upstream; not executed.
def reset(seed): pass
def act(obs): return [1.0] * 8

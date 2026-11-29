import os
DATA = os.path.expanduser(os.environ.get("QA_DATA", "~/live-data"))
CFG = dict(
    top=30, okx_n=10,                       # cryptos suivies / comparees entre plateformes
    start=1000.0,                           # capital fictif
    fee=0.001, perp_fee=0.0005, slip=0.0005,  # couts : frais taker spot, perp, slippage
    max_spread=0.003, stale=30,             # refus si spread > 0,3 % ou donnees vieilles > 30 s
    max_pos=6, max_expo=0.60, max_strat=0.30, max_pos_frac=0.10, kelly_mult=0.25,
    day_loss=0.03, max_dd=0.15,             # perte du jour -3 % = pause, drawdown -15 % = arret
    min_n=30, z_conf=1.0, ev_margin=0.0005, # validation : 30 trades mini, borne basse EV > 0,05 %
    publish=1800, ref_every=1800,
)

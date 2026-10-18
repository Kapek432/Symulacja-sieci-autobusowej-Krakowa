import pytest

from krakbus.calib import route_cli


def test_public_local_fit_refuses_holdout_before_loading_observations(tmp_path,monkeypatch):
    calls=[]
    monkeypatch.setattr(route_cli.fit,'main',lambda args:calls.append(args))
    args=['--snapshot','unused','--route','194','--output','unused','--registry',str(tmp_path)]
    with pytest.raises(ValueError,match='leave-line-out'):
        route_cli.main(args)
    assert not calls
    route_cli.main(['--snapshot','unused','--route','179','--output','unused'])
    assert len(calls)==1

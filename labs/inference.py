"""第 17 章。键值缓存、分块 softmax、量化和投机采样的数值检查。"""
from math import exp, floor, log, sqrt
from pathlib import Path
import json
import argparse


def kv_bytes(batch, length, layers, kv_heads, width, bytes_per_number):
    return 2 * batch * length * layers * kv_heads * width * bytes_per_number


def online(scores, values, cut):
    # 便于复算，值向量取一维。每块至少含一项有限分数。
    m, ell, u = -float('inf'), 0., 0.
    assert len(scores) == len(values) and len(scores) > 0 and cut>=1
    for i in range(0,len(scores),cut):
        s = scores[i:i+cut]
        v = values[i:i+cut]
        new_m = max(m, max(s))
        factor = exp(m-new_m)
        w = [exp(x-new_m) for x in s]
        ell = factor*ell + sum(w)
        u = factor*u + sum(x*y for x,y in zip(w,v))
        m = new_m
    return u/ell


def speculative(p, q):
    kept = [min(a,b) for a,b in zip(p,q)]
    remaining = [max(a-b,0.) for a,b in zip(p,q)]
    reject = sum(remaining)
    if reject == 0:
        return kept, 0., None
    return kept, reject, [v/reject for v in remaining]


def quantize(row):
    maximum = max(abs(x) for x in row)
    step = maximum/7 if maximum else 1.
    q = [min(7,max(-7,round(x/step))) for x in row]
    return step,q,[x*step for x in q]


def demo():
    p, q = [.6,.3,.1], [.3,.5,.2]
    kept,r,c = speculative(p,q)
    assert max(abs(u+r*v-z) for u,v,z in zip(kept,c,p)) < 1e-12
    assert speculative(p,p)[2] is None
    scores, values = [1., 0., 3., -2.], [2., 0., 1., 4.]
    ref = sum(exp(x)*v for x,v in zip(scores,values))/sum(map(exp,scores))
    for cut in (1,2,3,4):
        assert abs(online(scores,values,cut)-ref)<1e-12
    print('分块与完整加权和',online(scores,values,2),ref)
    print('直接接受的质量、拒绝概率、修正分布',kept,r,c)
    print('量化示例',quantize([-1.4,-.34,.31,1.12]))
    print('键值缓存字节数',kv_bytes(1,32768,24,2,64,2))
    return ref


def inspect_cache(local):
    import torch
    from real import load, encode, MODEL, REVISION
    tok, model = load(local)
    text = '依据通知，会议调整到周二下午。请核对日期。'
    ids = torch.tensor([encode(tok,text)])
    with torch.no_grad():
        full = model(ids, use_cache=False).logits[:, -1].clone()
        prefix = model(ids[:,:-1], use_cache=True).past_key_values
        result = model(ids[:, -1:], past_key_values=prefix, use_cache=True)
        part = result.logits[:, -1]
        cache = result.past_key_values.to_legacy_cache()
        pairs = [m for layer in cache for m in layer]
        size = sum(x.numel()*x.element_size() for x in pairs)
        cfg = model.config
        prediction = kv_bytes(1,ids.shape[1],cfg.num_hidden_layers,
                              cfg.num_key_value_heads,
                              cfg.hidden_size//cfg.num_attention_heads,
                              pairs[0].element_size())
        assert size == prediction
        assert int(full.argmax(-1)) == int(part.argmax(-1))
        assert float((part-full).abs().max()) < .005
        return dict(model=MODEL, revision=REVISION, text=text, ids=ids[0].tolist(),
                    layers=len(cache), key_shape=list(pairs[0].shape),
                    dtype=str(pairs[0].dtype), cache_bytes=size, predicted_bytes=prediction,
                    max_absolute_difference=float((part-full).abs().max()),
                    top_id=int(full.argmax(-1)), cached_id=int(part.argmax(-1)))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--inspect', action='store_true')
    parser.add_argument('--local', type=Path)
    args = parser.parse_args()
    if args.inspect:
        print(json.dumps(inspect_cache(args.local), ensure_ascii=False, indent=2))
    else:
        demo()

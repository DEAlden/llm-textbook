"""第 19 章。可离线复算，--online 仅读取元数据文件。"""
import argparse
import json
from pathlib import Path
from urllib.request import urlopen
from collections import Counter

VERSIONS = {
    'Qwen/Qwen4-35B-A3B': 'c93e56b88723044caa5fb44d752795e41f7a0cc8',
    'Qwen/Qwen4-35B-A3B-FP8': '96ea0a8503cae69ab63ba4710bce595e50d2998e',
}
ROOT = Path(__file__).resolve().parent


def summarize(config, index, meta):
    txt = config['text_config']
    counts = Counter(txt['layer_types'])
    assert sum(counts.values()) == txt['num_hidden_layers']
    files = [s for s in meta['siblings'] if s['rfilename'].endswith('.safetensors')]
    names = {s['rfilename'] for s in files}
    assert names == set(index['weight_map'].values())
    return dict(revision=meta['sha'], layers=dict(counts),
                maximum=txt['max_position_embeddings'], heads=txt['num_attention_heads'],
                kv_heads=txt['num_key_value_heads'], experts=txt['num_experts'],
                active=txt['num_experts_per_tok'], ngram=txt['ngram_vocab_size_base'],
                count_by_type=meta['safetensors']['parameters'],
                bytes_in_index=int(index['metadata']['total_size']),
                files=len(files), bytes_in_files=sum(x['size'] for x in files))


def online():
    out = {}
    for repo, rev in VERSIONS.items():
        base = f'https://huggingface.co/{repo}/raw/{rev}/'
        def get(url):
            with urlopen(url, timeout=45) as r:
                return json.load(r)
        meta = get(f'https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true')
        assert meta['sha']==rev
        out[repo] = summarize(get(base+'config.json'),get(base+'model.safetensors.index.json'),meta)
    return out


def check(rows):
    full, low = rows.values()
    assert [full['revision'], low['revision']] == list(VERSIONS.values())
    sizes = full['count_by_type']
    assert 2*sizes['BF16']+8*sizes['I64'] == full['bytes_in_index']
    print('16 位版本所占 GiB（索引）',full['bytes_in_index']/2**30)
    print('权重分片字节数之比', full['bytes_in_files']/low['bytes_in_files'])
    print('主干层类型计数',full['layers'])
    return True


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--online',action='store_true')
    args = ap.parse_args()
    snapshot = json.loads((ROOT/'results/cards.json').read_text(encoding='utf-8'))
    if args.online:
        now=online()
        if now!=snapshot:
            print(json.dumps(now,indent=2))
            raise SystemExit('上游元数据与归档有差异，按版本和索引文件核查。')
        print('版本、索引与模型元数据一致。')
    check(snapshot)

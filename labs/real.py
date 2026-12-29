"""固定修订版的本地分词、候选计分和对话示例。默认从公开模型库读取。"""
import argparse
from pathlib import Path
import json
import platform
import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = 'Qwen/Qwen2.5-0.5B-Instruct'
REVISION = '7ae557604adf67be50417f59c2c2f167def9a775'


def load(local=None, only_tokens=False):
    torch.set_num_threads(2)
    src = str(local) if local else MODEL
    kw = dict(local_files_only=True) if local else dict(revision=REVISION)
    tok = AutoTokenizer.from_pretrained(src, trust_remote_code=False, **kw)
    model = None if only_tokens else AutoModelForCausalLM.from_pretrained(
        src, use_safetensors=True, trust_remote_code=False, dtype=torch.float32,
        attn_implementation='eager', **kw
    ).eval()
    return tok, model


def encode(tok, text):
    return tok.encode(text, add_special_tokens=False)


def inspect_tokens(tok):
    samples = {}
    for s in ['权利', '的权', '的权利', '国家权', '国家权力', '国家权利', '权力', '力', '利',
              '人民行使国家权力', '中华人民共和国公民有受教育的权利', '国家 权力']:
        ids = encode(tok, s)
        assert tok.decode(ids) == s
        samples[s] = ids
    assert samples['的权'] == [9370, 40981]
    assert samples['的权利'] == [107905]
    assert samples['国家权'] == [99599, 40981]
    assert samples['国家权力'] == [99599, 105430]
    return samples


@torch.inference_mode()
def rank(tok, model, prefix, options):
    """比较固定编号前缀的下一个词元。每个候选须恰好占一个词元。"""
    pre = encode(tok, prefix)
    candidates = [encode(tok, s) for s in options]
    assert all(len(c) == 1 for c in candidates)
    assert all(tok.decode(pre+c) == prefix+s for s, c in zip(options, candidates))
    logits = model(input_ids=torch.tensor([pre]), use_cache=False).logits[0, -1]
    ids = [c[0] for c in candidates]
    probs = torch.softmax(logits, dim=-1)[ids]
    restricted = torch.softmax(logits[ids], dim=-1)
    return dict(prefix=prefix, prefix_ids=pre, choices=options, ids=ids,
                full=probs.tolist(), restricted=restricted.tolist())


@torch.inference_mode()
def answer(tok, model, question, system='请用中文简洁回答。', limit=48, penalty=1.1):
    text = tok.apply_chat_template([{'role':'system','content':system},
                                    {'role':'user','content':question}],
                                   tokenize=False, add_generation_prompt=True)
    ids = tok(text, return_tensors='pt', add_special_tokens=False)
    result = model.generate(**ids, do_sample=False, max_new_tokens=limit,
                            pad_token_id=tok.eos_token_id, use_cache=True,
                            temperature=None, top_p=None, top_k=None,
                            repetition_penalty=penalty, eos_token_id=[151645,151643])
    tail = result[0, ids.input_ids.size(1):]
    return dict(input_length=ids.input_ids.size(1), output_length=len(tail),
                question=question, answer=tok.decode(tail, skip_special_tokens=True))


def inspect_model(tok, model):
    counts = sum(p.numel() for p in model.parameters())
    cases = [
        ('人民行使国家', ['权力', '权利']),
        ('人民行使国家权', ['力', '利']),
        ('中华人民共和国公民有受教育的权', ['力', '利']),
        ('国家', ['权力', '权利']),
        ('依法享有', ['权力', '权利']),
    ]
    return dict(parameters=counts, ranking=[rank(tok, model, s, opts) for s, opts in cases])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--local', type=Path, help='已下载模型的目录')
    parser.add_argument('--tokens', action='store_true', help='只加载分词器')
    args = parser.parse_args()
    t, m = load(args.local, args.tokens)
    result = dict(model=MODEL, revision=REVISION, python=platform.python_version(),
                  torch=torch.__version__, transformers=transformers.__version__,
                  tokens=inspect_tokens(t))
    if m is not None:
        result.update(inspect_model(t, m))
    print(json.dumps(result, ensure_ascii=False, indent=2))

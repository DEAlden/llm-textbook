"""第 6 章。预归一化的因果 Transformer。只用 PyTorch 的基本张量运算。"""
from dataclasses import dataclass
import math
import torch
from torch import nn
import torch.nn.functional as F


@dataclass(frozen=True)
class Config:
    vocab: int = 128
    length: int = 32
    width: int = 48
    heads: int = 4
    inner: int = 96
    layers: int = 2


class Attention(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        d = cfg.width
        assert d % cfg.heads == 0
        self.heads = cfg.heads
        self.qkv = nn.Linear(d, 3*d, bias=False)
        self.out = nn.Linear(d, d, bias=False)
        mask = torch.ones(cfg.length, cfg.length, dtype=torch.bool).triu(1)
        self.register_buffer('future', mask, persistent=False)

    def forward(self, x):
        B, T, D = x.shape
        H = self.heads
        kdim = D // H
        # 每个投影先按最后一维分头，再将头维移到位置维之前。
        def split(a):
            return a.reshape(B, T, H, kdim).transpose(1, 2)
        q, k, v = map(split, self.qkv(x).chunk(3, dim=-1))
        scores = (q @ k.transpose(-2, -1)) / math.sqrt(kdim)
        a = scores.masked_fill(self.future[:T, :T], -torch.inf).softmax(-1)
        z = (a @ v).transpose(1, 2).reshape(B, T, D)
        return self.out(z)


class Block(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        d = cfg.width
        self.norm1 = nn.LayerNorm(d)
        self.attn = Attention(cfg)
        self.norm2 = nn.LayerNorm(d)
        self.ff = nn.Sequential(nn.Linear(d, cfg.inner, bias=False), nn.GELU(),
                                nn.Linear(cfg.inner, d, bias=False))

    def forward(self, x):
        u = x + self.attn(self.norm1(x))
        return u + self.ff(self.norm2(u))


class Decoder(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.token = nn.Embedding(cfg.vocab, cfg.width)
        self.position = nn.Embedding(cfg.length, cfg.width)
        self.blocks = nn.Sequential(*(Block(cfg) for _ in range(cfg.layers)))
        self.norm = nn.LayerNorm(cfg.width)
        self.readout = nn.Linear(cfg.width, cfg.vocab, bias=False)
        for m in self.modules():
            if isinstance(m, (nn.Linear, nn.Embedding)):
                nn.init.normal_(m.weight, std=.02)

    def forward(self, ids):
        T = ids.size(1)
        if T == 0 or T > self.cfg.length:
            raise ValueError(f'输入长度须在 1 到 {self.cfg.length} 之间')
        positions = torch.arange(T, device=ids.device)
        x = self.token(ids) + self.position(positions)
        return self.readout(self.norm(self.blocks(x)))


def params(c):
    d, f = c.width, c.inner
    return 2*c.vocab*d + c.length*d + c.layers*(4*d*d + 2*d*f + 4*d) + 2*d


@torch.no_grad()
def generate(model, ids, count, end=None):
    """贪心解码。窗口满时截取后缀，重新计算绝对位置。"""
    for _ in range(count):
        z = model(ids[:, -model.cfg.length:])
        next_id = z[:, -1, :].argmax(-1, keepdim=True)
        ids = torch.cat([ids, next_id], dim=1)
        if end is not None and ids.size(0) == 1 and next_id.item() == end:
            break
    return ids


def demo(seed=7):
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    c = Config()
    model = Decoder(c)
    total = sum(p.numel() for p in model.parameters())
    assert total == params(c)
    # 0、1 分别作为句首和结束。每行共有五个预测位置。
    seq = torch.tensor([[0, 4, 5, 6, 7, 1], [0, 8, 9, 6, 10, 1]])
    x, y = seq[:, :-1], seq[:, 1:]
    with torch.no_grad():
        ref = model(x)
        assert ref.shape == (2, 5, 128)
        other = x.clone()
        other[:, 3:] = 15
        alt = model(other)
        torch.testing.assert_close(ref[:, :3], alt[:, :3])
        assert not torch.allclose(ref[:, 3:], alt[:, 3:])
    opt = torch.optim.AdamW(model.parameters(), lr=.01, weight_decay=0.)
    losses = []
    for step in range(161):
        opt.zero_grad(set_to_none=True)
        z = model(x)
        loss = F.cross_entropy(z.flatten(0, 1), y.flatten())
        if step in (0, 1, 5, 10, 20, 40, 60, 80, 100, 120, 160):
            losses.append((step, loss.item(), z[:, 3].detach().softmax(-1)[:, 10].tolist()))
        if step == 160:
            break
        loss.backward()
        opt.step()
    pred = generate(model, x[:, :2], 4)
    if seed in (7, 17, 27):
        assert torch.equal(pred, seq)
    lower = 2 * math.log(2) / 10
    assert lower-1e-6 <= losses[-1][1]
    if seed in (7, 17, 27):
        assert losses[-1][1] < lower + .01
    print('参数量', total, '输出形状', tuple(ref.shape))
    print('更新次数、平均损失、两行在编号 6 后预测 10 的概率', losses)
    print('给定前两个词元后的完整结果', pred.tolist())
    print('理论下确界', lower)
    return dict(parameters=total, losses=losses, predictions=pred.tolist(), lower=lower)


if __name__ == '__main__':
    demo()

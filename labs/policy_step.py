"""第 11 章。用三个完整回答组成的有限策略核对两种更新。"""
from gradients import softmax
from preference import dpo_loss
import json
from math import exp, log, sqrt
from itertools import product


def dpo(theta,ref,beta=1.):
    a,b,_ = softmax(theta)
    d = log(a/ref[0]) - log(b/ref[1])
    f = -beta / (1+exp(beta*d))
    return dpo_loss(a,b,ref[0],ref[1],beta), [f,-f,0.]


def group_update(theta, actions, r, lr):
    p = softmax(theta)
    rewards=[r[i] for i in actions]
    ave = sum(rewards)/len(rewards)
    sd = sqrt(sum((x-ave)**2 for x in rewards)/len(rewards))
    if sd==0:
        return p, [0.]*len(theta)
    adv = [(v-ave)/sd for v in rewards]
    # 仅做一次，当前策略与采样策略相同，此处不使用额外的相对熵约束。
    grad=[sum(a*(int(i==j)-p[j]) for i,a in zip(actions,adv))/len(actions)
          for j in range(len(theta))]
    new = [t+lr*d for t,d in zip(theta,grad)]
    return softmax(new),grad


def run():
    ref=[.3,.2,.5]
    theta=list(map(log,ref))
    before,g = dpo(theta,ref)
    new=[x-.2*y for x,y in zip(theta,g)]
    after,_=dpo(new,ref)
    assert after<before
    for j in range(3):
        eps=1e-5
        plus=theta.copy()
        minus=theta.copy()
        plus[j]+=eps
        minus[j]-=eps
        assert abs((dpo(plus,ref)[0]-dpo(minus,ref)[0])/(2*eps)-g[j])<1e-9
    r=[1.,0.,0.]
    same,zero=group_update(theta,[1,1,2,2],r,.2)
    assert zero==[0.,0.,0.]
    p,grad=group_update(theta,[0,1,1,2],r,.2)
    assert p[0]>ref[0] and abs(sum(grad))<1e-12
    return dict(old=ref, dpo_gradient=g, dpo_start=before,dpo_after=after,
                dpo_probabilities=softmax(new), group_gradient=grad,
                group_probabilities=p, group_same_rewards=same)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))

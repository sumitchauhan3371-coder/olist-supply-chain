"""A single-period newsvendor decision over an adjustable coverage window."""
import math

def plan(item,stock=None,shock=0,weeks=1,margin=25,carry=5):
    if stock is None:
        stock=item['stock']
    if not (0<=stock<=10000 and 1<=weeks<=4 and -40<=shock<=80 and 1<=margin<=80 and 1<=carry<=30):
        raise ValueError('Scenario outside supported bounds')
    errors=item['errors']
    blocks=[sum(errors[i:i+weeks]) for i in range(len(errors)-weeks+1)]
    mid=sum(blocks)/len(blocks)
    scenarios=sorted(max(0,math.floor((item['forecast']*weeks+v-mid)*(1+shock/100)+.5)) for v in blocks)
    # A discrete cost minimum occurs at the critical fractile.
    quantile=margin/(margin+carry)
    target=max(stock,scenarios[math.ceil(quantile*len(scenarios))-1])
    def cost(s):
        shortage=sum(max(0,d-s) for d in scenarios)/len(scenarios)
        excess=sum(max(0,s-d) for d in scenarios)/len(scenarios)
        return (sum(d>s for d in scenarios)/len(scenarios),shortage*item['price']*margin/100,
                (shortage*margin+excess*carry)*item['price']/100)
    pre=cost(stock)
    post=cost(target)
    return dict(category=item['category'],coverage=weeks,stock=stock,order=target-stock,
                target=target,stockout=pre[0],residual=post[0],lost_margin=pre[1],
                cost=pre[2],after=post[2],saving=pre[2]-post[2])


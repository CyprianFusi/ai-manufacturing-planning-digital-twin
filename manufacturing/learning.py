import numpy as np
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from .data import FEATURES,features,QUALITY_FLOOR
class Predictor:
    def __init__(self,seed=42):
        self.seed=seed; self.models={}; self.radii={}
    def fit(self,train,cal):
        for target in ("duration_min","quality"):
            models={"forest":RandomForestRegressor(n_estimators=60,min_samples_leaf=3,n_jobs=1,random_state=self.seed),
                    "boosting":HistGradientBoostingRegressor(max_iter=120,l2_regularization=1,random_state=self.seed),
                    "mlp":make_pipeline(StandardScaler(),MLPRegressor(hidden_layer_sizes=(40,24),max_iter=400,early_stopping=True,random_state=self.seed))}
            for name,m in models.items():
                m.fit(train[FEATURES].to_numpy(),train[target]); self.models[target,name]=m
                res=np.sort(abs(cal[target]-m.predict(cal[FEATURES].to_numpy())))
                self.radii[target,name]=float(res[min(len(res),int(np.ceil((len(res)+1)*.9)))-1])
        return self
    def predict(self,target,x,model="boosting"):
        return self.models[target,model].predict(np.atleast_2d(np.asarray(x,float)))
    def interval(self,target,x,model="boosting"):
        p=self.predict(target,x,model); q=self.radii[target,model]; return p-q,p+q
    def options(self,jobs):
        # Batch prediction of all machine alternatives; reject options below quality bound.
        keys=[(j.id,o,m) for j in jobs for o in range(3) for m in (2*o,2*o+1)]
        by_id={j.id:j for j in jobs}
        x=np.array([features(by_id[j],o,m) for j,o,m in keys])
        dur=self.predict("duration_min",x); q,_=self.interval("quality",x)
        result={}
        for (j,o,m),d,l in zip(keys,dur,q):
            if l>=QUALITY_FLOOR: result.setdefault((j,o),[]).append((m,max(1,int(np.ceil(d))),float(l)))
        if len(result)!=3*len(jobs): raise ValueError("No model-feasible machine option for one or more operations; review required")
        return result

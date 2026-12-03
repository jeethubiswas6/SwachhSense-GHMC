"""
Predictive Analytics for Bin Fill Level
- Goal: Forecast hours_until_full to enable proactive collection
- Approach for Hackathon: Linear Regression on trailing window (interpretable, fast)
- Extended: Polynomial + Time-of-day features

Demonstrates Data Science value to judges.
"""
import numpy as np
from datetime import datetime, timedelta

# Simulate history for a bin
def simulate_history(hours=24, interval_min=15, start_fill=20, rate_per_hour=3.2):
    """Simulate realistic fill with noise + occasional dumps"""
    n = int(hours*60/interval_min)
    ts=[]; fill=[]
    cur=start_fill
    for i in range(n):
        cur += rate_per_hour * (interval_min/60) + np.random.normal(0,0.6)
        if np.random.rand()<0.04: # large dump
            cur+= np.random.uniform(8,14)
        cur=min(99, max(0,cur))
        ts.append(i*interval_min/60)
        fill.append(cur)
    return np.array(ts), np.array(fill)

def predict_hours_to_full(fill_series, interval_hours=0.25):
    """
    Input: fill_series (array, oldest->newest), e.g. last 48 readings =12h
    Returns: hours_to_full or None if not trending upward
    Method: linear regression y = m*x + c ; hours = (100 - current)/m
    """
    y=np.array(fill_series)
    x=np.arange(len(y))*interval_hours
    # filter outliers: remove spikes >3 sigma jump
    # simple robust: if diff >10% in single interval, cap it
    diffs=np.diff(y)
    # but keep dump events? For prediction, smooth with median filter size 3
    from scipy.ndimage import median_filter
    try:
        y_smooth=median_filter(y, size=3)
    except:
        y_smooth=y # scipy not available, fallback
        y_smooth=y
    m,c = np.polyfit(x, y_smooth, 1)
    if m <= 0.08: # less than 0.08% per hour = essentially stable
        return None, m
    current=y[-1]
    hours=(100-current)/m
    return max(0, float(hours)), float(m)

def evaluate():
    # Evaluate on 50 simulated bins
    errors=[]
    for _ in range(50):
        rate=np.random.uniform(1.5,4.5)
        start=np.random.uniform(10,40)
        x,y=simulate_history(hours=12, start_fill=start, rate_per_hour=rate)
        # use first 8h to predict remaining 4h
        train=y[:32] # 8h
        actual_hours=(100 - train[-1]) / rate if rate>0 else 999
        pred,_=predict_hours_to_full(train)
        if pred is not None:
            err=abs(pred-actual_hours)
            errors.append(err)
    print(f"Tested on 50 simulated bins")
    print(f"Mean Absolute Error: {np.mean(errors):.2f} hours")
    print(f"Median Error: {np.median(errors):.2f} hours")
    print(f"Within 2h accuracy: {sum(e<2 for e in errors)/len(errors)*100:.1f}%")

if __name__=="__main__":
    # quick sanity
    x,y=simulate_history(hours=12, start_fill=18, rate_per_hour=2.8)
    print("Recent fills:", y[-8:].round(1))
    pred, slope=predict_hours_to_full(y)
    print(f"Slope {slope:.2f}%/h -> Predicted hours to full: {pred}")
    print()
    # optionally run evaluation if scipy available
    try:
        evaluate()
    except Exception as e:
        print("Eval skipped:", e)
        # fallback no-scipy test
        y_test=np.array([20,23,26,29,33,36,39,42,45])
        p,_=predict_hours_to_full(y_test, interval_hours=1)
        print(f"Simple test y={y_test.tolist()} -> {p}h prediction")


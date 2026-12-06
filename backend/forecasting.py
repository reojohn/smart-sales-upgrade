"""Read-only, chronological forecasting. No fabricated dates or observations."""
import calendar
import json
import math
import re
import statistics as st
import warnings
from functools import lru_cache

MONTHS = {name.lower(): i for i in range(1, 13)
          for name in (calendar.month_name[i], calendar.month_abbr[i])}
MONTHS["sept"] = 9
MODELS = {"Naive": 1, "Moving Average": 3, "Linear Regression": 3,
          "Exponential Smoothing": 4, "ARIMA": 12, "Holt-Winters": 24, "SARIMA": 24}
MAX_HISTORY = 120

def parse_period(value):
    if not isinstance(value, str):
        raise ValueError("Invalid month.")
    value = value.strip().lower()
    if value in MONTHS:
        return False, MONTHS[value] - 1
    m = re.fullmatch(r"(\d{4})-(0[1-9]|1[0-2])", value)
    if m and 1900 <= int(m[1]) <= 9998:
        return True, int(m[1]) * 12 + int(m[2]) - 1
    raise ValueError("Use YYYY-MM (or existing month names for legacy records).")

def label(period, dated):
    if dated:
        year, month = divmod(period, 12)
        return f"{year:04d}-{month+1:02d}"
    return calendar.month_abbr[period % 12 + 1] + (" (following cycle)" if period >= 12 else "")

def prepare(rows, require_dates=False):
    values = {}
    kinds = set()
    for row in rows:
        dated, period = parse_period(row.get("month"))
        if require_dates and not dated:
            raise ValueError("Product history requires YYYY-MM.")
        kinds.add(dated)
        if len(kinds) > 1:
            raise ValueError("Mixed dated and undated records. Add the actual year to every legacy month before forecasting.")
        if period in values:
            raise ValueError("Duplicate monthly periods. Resolve duplicates before forecasting.")
        v = row.get("sales")
        if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
            raise ValueError("Invalid sales amount.")
        values[period] = float(v)
    if not values:
        return [], [], False, 0
    dated = kinds.pop()
    first, last = min(values), max(values)
    # Large gaps are not materialized without limit.
    if last - first > 1200:
        raise ValueError("History spans more than 100 years. Check dates.")
    periods = list(range(first, last + 1))
    history = [values.get(i) for i in periods]
    return periods, history, dated, history.count(None)

def predict(name, y, horizon):
    """Fit only the supplied past. All forecasts are non-negative."""
    if len(y) < MODELS[name]:
        raise ValueError("Insufficient history")
    if name == "Naive":
        result = [y[-1]] * horizon
    elif name == "Moving Average":
        result = [st.mean(y[-3:])] * horizon
    elif name == "Linear Regression":
        n = len(y)
        mx = (n-1)/2
        my = st.mean(y)
        slope = sum((i-mx)*(v-my) for i,v in enumerate(y)) / sum((i-mx)**2 for i in range(n))
        result = [my+slope*(n+i-mx) for i in range(horizon)]
    else:
        # Suppress fit warnings locally, never globally; reject nonconverged fits.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if name in ("Exponential Smoothing", "Holt-Winters"):
                from statsmodels.tsa.holtwinters import ExponentialSmoothing
                fit = ExponentialSmoothing(y, trend=None if name=="Exponential Smoothing" else "add",
                    seasonal=None if name=="Exponential Smoothing" else "add",
                    seasonal_periods=None if name=="Exponential Smoothing" else 12,
                    initialization_method="estimated").fit(optimized=True)
                if not bool((getattr(fit, "mle_retvals", {}) or {}).get("success", True)):
                    raise ValueError("Fit did not converge")
            elif name == "ARIMA":
                from statsmodels.tsa.arima.model import ARIMA
                fit = ARIMA(y, order=(1,1,0)).fit()
                if not fit.mle_retvals.get("converged", True):
                    raise ValueError("Fit did not converge")
            else:
                from statsmodels.tsa.statespace.sarimax import SARIMAX
                fit = SARIMAX(y, order=(1,0,0), seasonal_order=(0,1,0,12),
                    enforce_stationarity=False, enforce_invertibility=False).fit(disp=False, maxiter=50)
                if not fit.mle_retvals.get("converged", True):
                    raise ValueError("Fit did not converge")
            result = fit.forecast(horizon)
    result = [float(x) for x in result]
    if len(result) != horizon or any(not math.isfinite(x) for x in result):
        raise ValueError("Invalid forecast")
    return [max(0.0, x) for x in result]

def metrics(actual, predicted, scales):
    errors = [abs(a-p) for a,p in zip(actual,predicted)]
    denom = sum(abs(a) for a in actual)
    return {"mae": round(st.mean(errors), 4),
            "rmse": round(math.sqrt(st.mean(e*e for e in errors)), 4),
            "wape": round(100*sum(errors)/denom, 4) if denom else None,
            "mase": round(st.mean(e/s for e,s in zip(errors, scales)),4)
                    if all(s>0 for s in scales) else None,
            "samples": len(errors)}

def evaluate(name, y, origins):
    actual, predicted, scales = [], [], []
    for i in origins:
        train = y[:i]
        predicted.append(predict(name, train, 1)[0])
        actual.append(y[i])
        scales.append(st.mean(abs(b-a) for a,b in zip(train,train[1:])) if len(train)>1 else 0)
    return metrics(actual,predicted,scales), [a-p for a,p in zip(actual,predicted)]

def empty(message, status="insufficient_data"):
    return {"status":status,"message":message,"selected_model":None,"prediction":None,
            "forecasts":[],"metrics":None,"evaluation_type":None,"models":[],
            "history":{"months":[],"sales":[]},"observations":0,"training_observations":0,
            "missing_periods":0,"date_basis":None,"next_period":None}

@lru_cache(maxsize=64)
def _forecast(serialized, horizon, require_dates):
    rows = json.loads(serialized)
    try:
        periods, history, dated, gaps = prepare(rows, require_dates)
    except ValueError as e:
        return empty(str(e), "invalid_history")
    if not history:
        return empty("No monthly observations available.")
    y = []
    for v in reversed(history):
        if v is None:
            break
        y.append(v)
    y = list(reversed(y))[-MAX_HISTORY:]
    n = len(y)
    result = empty("")
    result.update(history={"months":[label(i,dated) for i in periods],"sales":history},
        observations=len(rows),training_observations=n,missing_periods=gaps,
        date_basis="dated" if dated else "legacy_single_cycle_assumption",
        next_period=label(periods[-1]+1,dated))
    notes = []
    if not dated:
        notes.append("Legacy month names are treated as one calendar cycle; actual years are unknown. Use YYYY-MM to confirm chronology.")
    if gaps:
        notes.append(f"{gaps} missing month(s); only the most recent uninterrupted history is used for fitting and evaluation.")
    # At least 3 common selection origins, with minimum 3 training observations.
    # For sufficiently long histories reserve the last 3 (or 8) observations for
    # an independent rolling holdout; selection does not see these targets.
    holdout_n = 8 if n >= 36 else 3 if n >= 12 else 0
    selection_end = n-holdout_n
    eligible = [name for name,m in MODELS.items() if selection_end >= max(3,m)+3]
    origins = list(range(max(max([MODELS[m] for m in eligible],default=3),3,selection_end-6),selection_end))
    candidates = []
    if len(origins)>=3:
        for name in eligible:
            try:
                score,_ = evaluate(name,y,origins)
                future = predict(name,y[:selection_end],horizon)
                candidates.append((score["mae"],name,score))
            except Exception:
                # An unavailable/nonconverged model never receives a synthetic score.
                continue
    ranking = sorted(candidates, key=lambda x:(x[0],list(MODELS).index(x[1])))
    chosen = ranking[0][1] if ranking else None
    if chosen is not None:
        try:
            future = predict(chosen,y,horizon)
        except Exception:
            chosen = None
            notes.append("Selected model failed final fit; using an unscored naive fallback.")
    if chosen is None:
        chosen = "Naive"
        future = predict(chosen,y,horizon)
        result.update(status="provisional",message="")
        notes.append("Insufficient common backtesting observations; naive baseline only, no measured accuracy.")
    else:
        result.update(status="evaluated",models=[{"model":name,**score} for _,name,score in ranking])
        if holdout_n:
            try:
                score,residuals = evaluate(chosen,y,range(selection_end,n))
                result.update(metrics=score,evaluation_type="rolling_holdout")
                # A descriptive one-step range only; not a calibrated confidence interval.
                if len(residuals)>=8:
                    result["one_step_error_range"] = {
                        "lower":round(max(0,future[0]+min(residuals)),2),
                        "upper":round(max(0,future[0]+max(residuals)),2),
                        "method":"Observed holdout residual range; not a probability interval"}
            except Exception:
                notes.append("Selected model could not complete holdout; no independent score available.")
        else:
            result.update(metrics=next(s for _,m,s in ranking if m==chosen),
                          evaluation_type="selection_backtest")
            notes.append("Metrics are model-selection backtest results, not independent test performance.")
        if holdout_n:
            notes.append("Model selected on earlier rolling folds; final score uses later rolling one-step holdout.")
    result.update(selected_model=chosen,prediction=round(future[0],2),
        forecasts=[{"period":label(periods[-1]+i+1,dated),"value":round(v,2)} for i,v in enumerate(future)],
        message=" ".join(notes) or "Forecasts use recorded historical observations.")
    return result

def forecast(rows,horizon=1,require_dates=False):
    # Cache by actual history, not by file mtime or unrelated inventory updates.
    if horizon not in (1,3,6):
        raise ValueError("Horizon must be 1, 3, or 6 months.")
    return _forecast(json.dumps([{"month":r.get("month"),"sales":r.get("sales")} for r in rows],sort_keys=True,allow_nan=False),horizon,require_dates)

def product_forecasts(products):
    output=[]
    for product in products:
        records=product.get("demand_history",[])
        result=forecast([{"month":r["month"],"sales":r["units"]} for r in records],require_dates=True)
        last=result["history"]["sales"][-1] if result["history"]["sales"] else None
        value=result["prediction"]
        # No forecast for a single observation; never infer demand from revenue.
        if result["training_observations"] < 2:
            value=None
        trend="Unavailable" if value is None else "Up" if value>last else "Down" if value<last else "Stable"
        output.append({"product":product["product"],"id":product["id"],"last_sales":product["last_sales"],
            "stock":product["stock"],"last_demand":last,"forecast":value,"trend":trend,
            "forecast_period":result["next_period"] if value is not None else None,
            "forecast_model":result["selected_model"] if value is not None else None,
            "forecast_status":result["status"] if value is not None else "insufficient_data",
            "forecast_message":result["message"] if value is not None else "Add at least two consecutive dated monthly unit-sales totals. Legacy sales are not demand history.",
            "history":result["history"] if records else None,"demand_history":records,
            "metrics":result["metrics"] if value is not None else None,
            "evaluation_type":result["evaluation_type"] if value is not None else None})
    return output

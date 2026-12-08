"""Three demand forecasts, evaluated in chronological order."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs' / 'simplified' / 'results'
FIG = ROOT / 'outputs' / 'simplified' / 'figures'
CUTOFF = '2026-09-01'
FOLDS = [('2026-03-01', '2026-05-01'),
         ('2026-05-01', '2026-07-01'),
         ('2026-07-01', CUTOFF)]
MODELS = ['weekday_mean', 'weekday_period_mean', 'ridge_promotions']
LABELS = ['Weekday average', 'Seasonal average', 'Ridge regression']
CAT = ['weekday', 'academic_period']
FEATURES = ['spring_break', 'thanksgiving_break', 'finals_study_period',
            'commencement_day', 'home_football_game', 'home_hockey_game',
            'summer_tuesday', 'patio_extended_season_proxy', 'fac',
            'senior_thursday', 'special_event', 'live_music',
            'graduation_special', 'breakfast_klub', 'hockey_pregame']
ALPHAS = [1, 10, 50, 100]


def forecast(model, train, future, alpha=1):
    """Learn from past observations only, then forecast the supplied dates."""
    # Model 1: mean attendance on each weekday. For an unseen weekday,
    # use the overall training mean instead.
    weekday = train.groupby('weekday').throughput.mean()
    prediction = future.weekday.map(weekday).fillna(train.throughput.mean()).to_numpy().copy()
    if model == 'weekday_mean':
        return prediction

    # Model 2: weekday + academic period. Small groups use Model 1.
    if model == 'weekday_period_mean':
        groups = train.groupby(CAT).throughput.agg(['mean', 'size'])
        for i, key in enumerate(zip(future.weekday, future.academic_period)):
            if key in groups.index and groups.loc[key, 'size'] >= 3:
                prediction[i] = groups.loc[key, 'mean']
        return prediction

    if model != 'ridge_promotions':
        raise ValueError(f'Unknown model: {model}')
    # Model 3: encode categories and standardize numeric features using
    # training data only. Ridge minimizes squared error + an L2 penalty.
    preprocess = ColumnTransformer([
        ('categories', OneHotEncoder(handle_unknown='ignore'), CAT),
        ('numeric', StandardScaler(), FEATURES)])
    ridge = Pipeline([('preprocess', preprocess),
                      ('regression', Ridge(alpha=alpha, solver='lsqr'))])
    ridge.fit(train[CAT + FEATURES], train.throughput)
    # Negative customer counts are not meaningful.
    return np.maximum(0, ridge.predict(future[CAT + FEATURES]))


def prediction_rows(model, train, future, alpha, fold):
    prediction = forecast(model, train, future, alpha)
    threshold = train.throughput.quantile(.75)
    return pd.DataFrame({'date': future.date, 'actual': future.throughput,
                         'predicted': prediction, 'model': model,
                         'high_demand': future.throughput >= threshold,
                         'threshold': threshold, 'fold': fold,
                         'historical_labor_hours': future.labor_hours,
                         'weekday': future.weekday,
                         'home_football_game': future.home_football_game})


def validate(model, development, alpha):
    # Expanding windows: each validation date is later than its training dates.
    pieces = []
    for start, end in FOLDS:
        train = development[development.date < start]
        future = development[(development.date >= start) & (development.date < end)]
        assert len(train) and len(future) and train.date.max() < future.date.min()
        pieces.append(prediction_rows(model, train, future, alpha, start))
    return pd.concat(pieces, ignore_index=True)


def summarize(rows, split):
    results = []
    for model in MODELS:
        group = rows[rows.model == model]
        for subset, part in [('all', group), ('high_demand', group[group.high_demand])]:
            error = part.predicted - part.actual
            results.append({'split': split, 'model': model, 'subset': subset,
                            'n': len(part), 'mae': error.abs().mean(),
                            'rmse': np.sqrt((error ** 2).mean()),
                            'underprediction_rate': (error < 0).mean(),
                            'mean_bias': error.mean()})
    return pd.DataFrame(results)


def main():
    df = pd.read_csv(ROOT / 'data' / 'processed' / 'modeling_dataset.csv', parse_dates=['date'])
    df = df.sort_values('date')
    # Allow the user-renamed KK Tuesday column without modifying source data.
    if 'summer_tuesday' not in df:
        for alias in ['kk_tuesday', 'kk-tuesday', 'kk_tuesdays']:
            if alias in df:
                df = df.rename(columns={alias: 'summer_tuesday'})
                break
    assert df.date.is_unique
    assert (df[['throughput', 'labor_hours']] > 0).all().all()
    assert df[CAT + FEATURES].notna().all().all(), 'Missing predictor values'
    development = df[df.date < CUTOFF]
    holdout = df[df.date >= CUTOFF]
    assert len(development) and len(holdout)
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)

    # Tune the ridge penalty exclusively using development validation MAE.
    tuning = []
    ridge_runs = {}
    for alpha in ALPHAS:
        run = validate('ridge_promotions', development, alpha)
        mae = (run.predicted - run.actual).abs().mean()
        tuning.append({'alpha': alpha, 'validation_mae': mae})
        ridge_runs[alpha] = run
    best_alpha = min(tuning, key=lambda row: row['validation_mae'])['alpha']
    pd.DataFrame(tuning).to_csv(OUT / 'ridge_tuning.csv', index=False)
    dev_predictions = pd.concat([validate(MODELS[0], development, None),
                                 validate(MODELS[1], development, None),
                                 ridge_runs[best_alpha]], ignore_index=True)
    dev_metrics = summarize(dev_predictions, 'development_cv')
    all_dev = dev_metrics[dev_metrics.subset == 'all']
    selected = all_dev.loc[all_dev.mae.idxmin(), 'model']

    # Freeze model selection, refit on all development dates, then test once.
    holdout_predictions = pd.concat([
        prediction_rows(model, development, holdout, best_alpha, CUTOFF)
        for model in MODELS], ignore_index=True)
    holdout_metrics = summarize(holdout_predictions, 'holdout')
    metrics = pd.concat([dev_metrics, holdout_metrics], ignore_index=True)
    dev_predictions.to_csv(OUT / 'development_predictions.csv', index=False)
    holdout_predictions.to_csv(OUT / 'holdout_predictions.csv', index=False)
    metrics.to_csv(OUT / 'model_metrics.csv', index=False)
    info = {'selected_model': selected, 'ridge_alpha': best_alpha,
            'development_days': len(development), 'holdout_days': len(holdout),
            'holdout_high_demand_threshold': float(development.throughput.quantile(.75)),
            'folds': FOLDS, 'features': CAT + FEATURES,
            'note': 'Retrospective holdout previously explored descriptively; promotion flags and patio season are partly inferred.'}
    (OUT / 'model_selection.json').write_text(json.dumps(info, indent=2))

    # One model comparison figure, separate from the five descriptive figures.
    values = holdout_metrics[holdout_metrics.subset == 'all'].set_index('model').loc[MODELS, 'mae']
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    bars = ax.bar(LABELS, values, color=['#A4AFBA', '#A4AFBA', '#7A2337'], width=.6)
    ax.bar_label(bars, labels=[f'{v:,.1f}' for v in values], padding=5, fontsize=12)
    ax.set_ylim(0, max(values)*1.2)
    ax.set_ylabel('Mean absolute error (recorded entries)')
    ax.set_title('Which model predicts attendance best?', loc='left', fontweight='bold')
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y', alpha=.2); ax.set_axisbelow(True)
    fig.text(.02,.015,f'{len(holdout)} eligible Sep-Oct holdout dates. Lower is better. Model chosen on earlier validation data.',fontsize=9,color='#475569')
    fig.tight_layout(rect=[0,.065,1,1]); fig.savefig(FIG / '06_model_comparison.png', dpi=180, facecolor='white'); plt.close(fig)
    print(f'Development: {len(development)} | Holdout: {len(holdout)}')
    print(f'Ridge alpha: {best_alpha} | Selected model: {selected}')
    print(f'High-demand threshold: {info["holdout_high_demand_threshold"]:.1f} entries')
    print(metrics[['split','model','subset','n','mae','rmse','underprediction_rate']].round(2).to_string(index=False))


if __name__ == '__main__':
    main()

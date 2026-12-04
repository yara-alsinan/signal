"""Chart-ready calculations from the same pinned financial comparison."""

def chart_data(figures):
    metrics = figures['metrics']
    periods = figures['period_labels']
    cash_conversion = {p: metrics['Operating cash flow'][p] / metrics['Revenue'][p] * 100 for p in ('prior', 'current')}
    result = {'cash_conversion_percent': cash_conversion,
              'cash_conversion_change_pp': cash_conversion['current'] - cash_conversion['prior'],
              'cash_gap_pp': figures['revenue_minus_cash_flow_growth_percentage_points'],
              'business': [], 'profitability': [], 'per_share': []}
    for p in ('prior', 'current'):
        period = periods[p]
        result['business'].append({'Period': period, 'Revenue ($B)': metrics['Revenue'][p]/1e9,
                                   'Operating cash flow ($B)': metrics['Operating cash flow'][p]/1e9})
        result['profitability'].append({'Period': period, 'Operating margin (%)': figures['operating_margin_percent'][p],
                                        'Cash flow / revenue (%)': cash_conversion[p]})
        result['per_share'].append({'Period': period, 'Diluted EPS ($/share)': metrics['Diluted EPS'][p],
                                   'Weighted-average diluted shares (B)': metrics['Diluted weighted-average shares'][p]/1e9})
    result['growth'] = [{'Measure': name, 'Growth (%)': metrics[name]['growth_percent']}
                       for name in ('Revenue','Operating cash flow','Operating income','Net income','Diluted EPS')]
    return result

@extends('layouts.app')
@section('title',__('Evaluation report'))
@section('content')
<div class="interface-page">
<header class="interface-heading interface-heading--actions"><div><h1><bdi>{{ $run->name }}</bdi></h1><p>{{ __('interface.audit.eval_samples', ['count' => $report['sample_count'], 'synthetic' => $report['origins']['synthetic'] ?? 0, 'real' => $report['origins']['real'] ?? 0]) }}</p></div><div><a href="{{ route('evaluation.download', $run->id) }}">{{ __('Download report JSON') }}</a><a href="{{ route('evaluation.index') }}">{{ __('Evaluation Lab') }}</a></div></header>
<section><h2>{{ __('Dataset and reproducibility') }}</h2><p>{{ $report['source'] }}</p><dl><div><dt>{{ __('Dataset SHA-256') }}</dt><dd>{{ $report['dataset_sha256'] }}</dd></div><div><dt>{{ __('Rules SHA-256') }}</dt><dd>{{ $report['analysis']['rules_sha256'] }}</dd></div></dl><p>{{ __('Positive means phishing. Red-only treats caution as non-positive; red-or-yellow treats caution as positive. Neither policy establishes message authenticity. N/A means the metric denominator is zero.') }}</p><p>{{ __('interface.audit.eval_without_url', ['count' => $report['samples_without_urls']]) }}</p></section>
@php($percent = fn ($value) => $value === null ? __('interface.audit.eval_na') : number_format($value * 100, 1).'%')
@foreach(['all' => 'All uploaded samples', 'synthetic' => 'Synthetic samples only', 'real' => 'Uploader-labeled real samples only', 'arabic' => __('message.arabic'), 'english' => __('message.english')] as $group => $groupLabel)
@if(!isset($report['variants']['combined']['metrics'][$group])) @continue @endif
<section><h2>{{ __($groupLabel) }}</h2>
@foreach(['red_only' => 'Red-only threshold', 'red_or_yellow' => 'Red-or-yellow threshold'] as $threshold => $thresholdLabel)
<h3>{{ __($thresholdLabel) }}</h3><div><div class="table-wrap" tabindex="0" role="region" aria-label="{{ __('interface.audit.table') }}"><table><thead><tr><th>{{ __('Variant') }}</th><th>n</th><th>{{ __('Precision') }}</th><th>{{ __('Recall') }}</th><th>F1</th><th>{{ __('False positive rate') }}</th><th>TP / FP / FN / TN</th></tr></thead><tbody>
@foreach($report['variants'] as $name => $variant)
@php($metrics = $variant['metrics'][$group][$threshold])
<tr><th>{{ __('interface.audit.eval_variant.'.$name) }}</th><td>{{ $variant['metrics'][$group]['count'] }}</td><td>{{ $percent($metrics['precision']) }}</td><td>{{ $percent($metrics['recall']) }}</td><td>{{ $percent($metrics['f1']) }}</td><td>{{ $percent($metrics['false_positive_rate']) }}</td><td>{{ $metrics['tp'] }} / {{ $metrics['fp'] }} / {{ $metrics['fn'] }} / {{ $metrics['tn'] }}</td></tr>
@endforeach
</tbody></table></div></div>
@endforeach
</section>
@endforeach
<section><h2>{{ __('Timing and sample-level findings') }}</h2>
@foreach($report['variants'] as $name => $variant)
<h3>{{ __('interface.audit.eval_variant.'.$name) }}</h3><p>{{ __('interface.audit.eval_timing', ['median' => $variant['median_ms'], 'total' => $variant['total_ms'], 'count' => $variant['manual_review_count']]) }}</p><details><summary>{{ __('Inspect predictions (first 50; all IDs are in the JSON download)') }}</summary><div class="table-wrap" tabindex="0" role="region" aria-label="{{ __('interface.audit.table') }}"><table><thead><tr><th>ID</th><th>{{ __('Label') }}</th><th>{{ __('Origin') }}</th><th>{{ __('Prediction') }}</th></tr></thead><tbody>@foreach(array_slice($variant['predictions'], 0, 50) as $prediction)<tr><td>{{ $prediction['id'] }}</td><td>{{ $prediction['label'] }}</td><td>{{ __('interface.audit.eval_origin.'.$prediction['origin']) }}</td><td>{{ $prediction['predicted'] }}</td></tr>@endforeach</tbody></table></div></details>
@endforeach
</section><section><h2>{{ __('Limits of this experiment') }}</h2><ul>@foreach($report['limitations'] as $limitation)<li>{{ $limitation }}</li>@endforeach</ul></section>
<form method="POST" action="{{ route('evaluation.destroy', $run->id) }}">@csrf @method('DELETE')<label><input type="checkbox" name="confirm" value="1" required> {{ __('Delete this saved evaluation report.') }}</label><button>{{ __('Delete report') }}</button></form>
</div>
@endsection

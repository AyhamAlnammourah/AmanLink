@extends('layouts.app')
@section('title', 'Evaluation report')
@section('content')
<div class="workspace-header"><div><span class="eyebrow">FIXED-RULE BENCHMARK</span><h1>{{ $run->name }}</h1><p>{{ $report['sample_count'] }} labeled samples · {{ $report['origins']['synthetic'] ?? 0 }} synthetic · {{ $report['origins']['real'] ?? 0 }} uploader-labeled real</p></div><div class="result-actions"><a class="btn btn--primary" href="{{ route('evaluation.download', $run->id) }}">Download report JSON</a><a class="btn btn--ghost" href="{{ route('evaluation.index') }}">Evaluation Lab</a></div></div>
<section class="result-section"><h2>Dataset and reproducibility</h2><p>{{ $report['source'] }}</p><dl class="profile-saved-details"><div><dt>Dataset SHA-256</dt><dd>{{ $report['dataset_sha256'] }}</dd></div><div><dt>Rules SHA-256</dt><dd>{{ $report['analysis']['rules_sha256'] }}</dd></div></dl><p>Positive means phishing. Red-only treats caution as non-positive; red-or-yellow treats caution as positive. Neither policy establishes message authenticity. N/A means the metric denominator is zero.</p><p class="field-hint">{{ $report['samples_without_urls'] }} samples have no visible URL. The URL-only variant has no URL evidence for those samples. No message text was retained.</p></section>
@php($percent = fn ($value) => $value === null ? 'N/A' : number_format($value * 100, 1).'%')
@foreach(['all' => 'All uploaded samples', 'synthetic' => 'Synthetic samples only', 'real' => 'Uploader-labeled real samples only', 'arabic' => __('message.arabic'), 'english' => __('message.english')] as $group => $groupLabel)
@if(!isset($report['variants']['combined']['metrics'][$group])) @continue @endif
<section class="result-section"><h2>{{ $groupLabel }}</h2>
@foreach(['red_only' => 'Red-only threshold', 'red_or_yellow' => 'Red-or-yellow threshold'] as $threshold => $thresholdLabel)
<h3>{{ $thresholdLabel }}</h3><div class="table-scroll"><table class="headers-table"><thead><tr><th>Variant</th><th>n</th><th>Precision</th><th>Recall</th><th>F1</th><th>False positive rate</th><th>TP / FP / FN / TN</th></tr></thead><tbody>
@foreach($report['variants'] as $name => $variant)
@php($metrics = $variant['metrics'][$group][$threshold])
<tr><th>{{ str_replace('_', ' ', $name) }}</th><td>{{ $variant['metrics'][$group]['count'] }}</td><td>{{ $percent($metrics['precision']) }}</td><td>{{ $percent($metrics['recall']) }}</td><td>{{ $percent($metrics['f1']) }}</td><td>{{ $percent($metrics['false_positive_rate']) }}</td><td>{{ $metrics['tp'] }} / {{ $metrics['fp'] }} / {{ $metrics['fn'] }} / {{ $metrics['tn'] }}</td></tr>
@endforeach
</tbody></table></div>
@endforeach
</section>
@endforeach
<section class="result-section"><h2>Timing and sample-level findings</h2>
@foreach($report['variants'] as $name => $variant)
<h3>{{ str_replace('_', ' ', $name) }}</h3><p>Median {{ $variant['median_ms'] }} ms · Total {{ $variant['total_ms'] }} ms · {{ $variant['manual_review_count'] }} caution results</p><details><summary>Inspect predictions (first 50; all IDs are in the JSON download)</summary><table class="headers-table"><thead><tr><th>ID</th><th>Label</th><th>Origin</th><th>Prediction</th></tr></thead><tbody>@foreach(array_slice($variant['predictions'], 0, 50) as $prediction)<tr><td>{{ $prediction['id'] }}</td><td>{{ $prediction['label'] }}</td><td>{{ $prediction['origin'] }}</td><td>{{ $prediction['predicted'] }}</td></tr>@endforeach</tbody></table></details>
@endforeach
</section><section class="result-section"><h2>Limits of this experiment</h2><ul>@foreach($report['limitations'] as $limitation)<li>{{ $limitation }}</li>@endforeach</ul></section>
<form method="POST" action="{{ route('evaluation.destroy', $run->id) }}">@csrf @method('DELETE')<label class="consent-label"><input type="checkbox" name="confirm" value="1" required> Delete this saved evaluation report.</label><button class="btn btn--ghost">Delete report</button></form>
@endsection

@extends('layouts.app')
@section('title',__('eval_lab.title'))
@section('content')
<div class="interface-page">
<section><h1>{{ __('eval_lab.title') }}</h1><p>{{ __('eval_lab.note') }}</p><p>{{ __('eval_lab.coverage') }}</p><p>{{ __('eval_lab.language_note') }}</p>
<p>{{ __('eval_lab.n') }}: {{ $report['sample_count'] }}</p><p>{{ __('eval_lab.dataset_hash') }}: <code dir="ltr">{{ $report['dataset_sha256'] }}</code><br>{{ __('eval_lab.rules_hash') }}: <code dir="ltr">{{ $report['rules_sha256'] }}</code></p><a href="{{ route('evaluation.download',$run->id) }}">{{ __('eval_lab.download') }}</a></section>
@foreach(\App\Services\EvaluationLab::KINDS as $kind)
<section data-evaluation-kind="{{ $kind }}"><h2>{{ __('eval_lab.'.$kind) }}</h2>
@foreach(\App\Services\EvaluationLab::SCANNERS as $scanner)
<details><summary>{{ __('eval_lab.scanners.'.$scanner) }}</summary>
@foreach(\App\Services\EvaluationLab::LANGUAGES as $lang)
@php($group=$report['groups'][$kind][$scanner][$lang])
<h3>{{ __('eval_lab.lang.'.$lang) }}</h3><p>{{ __('eval_lab.n') }}: {{ $group['count'] }} · {{ __('eval_lab.scored') }}: {{ $group['scored'] }} · {{ __('eval_lab.unavailable_count') }}: {{ $group['unavailable'] }} · {{ __('eval_lab.skipped') }}: {{ $group['not_applicable'] }}</p>
<div><div class="table-wrap" tabindex="0" role="region" aria-label="{{ __('interface.audit.table') }}"><table><thead><tr><th>{{ __('eval_lab.verdict') }}</th><th>{{ __('eval_lab.support') }}</th><th>{{ __('eval_lab.precision') }}</th><th>{{ __('eval_lab.recall') }}</th><th>{{ __('eval_lab.f1') }}</th><th>{{ __('eval_lab.confusion') }}</th></tr></thead><tbody>
@foreach($group['verdicts'] as $verdict=>$m)<tr><th>{{ __('experience.verdict.'.$verdict) }}</th><td>{{ $m['support'] }}</td>@foreach(['precision','recall','f1'] as $metric)<td>{{ $m[$metric]===null?__('eval_lab.undefined'):number_format($m[$metric]*100,1).'%' }}</td>@endforeach<td>{{ $m['tp'] }} / {{ $m['fp'] }} / {{ $m['fn'] }} / {{ $m['tn'] }}</td></tr>@endforeach
</tbody></table></div></div>@endforeach</details>@endforeach</section>@endforeach
</div>
@endsection

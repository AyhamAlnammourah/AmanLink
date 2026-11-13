@extends('layouts.app')
@section('title',__($admin?'eval_lab.admin':'eval_lab.mine'))
@section('content')
<section class="legal-page"><h1>{{ __($admin?'eval_lab.admin':'eval_lab.mine') }}</h1><p>{{ __('eval_lab.note') }}</p>
@if($admin)<a href="{{ route('feedback.export') }}">{{ __('eval_lab.export') }}</a><p>{{ __('eval_lab.formula_note') }}</p>@endif
@forelse($items as $item)<article class="legal-section"><h2>#{{ $item->id }} · {{ $item->scan_type }}</h2><p>{{ __('eval_lab.status.'.$item->review_status) }} · {{ __($item->has_raw?'eval_lab.raw_saved':'eval_lab.metadata_only') }}</p><p>{{ __('eval_lab.'.$item->assessment) }} · {{ $item->predicted ? __('experience.verdict.'.$item->predicted) : __('eval_lab.unavailable_count') }}</p>
@if($admin)
@if($item->has_raw)<pre class="experience-code" dir="auto">{{ json_encode(\App\Services\TechnicalResponse::redact($item->raw_sample),JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT) }}</pre>@endif
<form method="POST" action="{{ route('feedback.review',$item) }}">@csrf @method('PUT')<label>{{ __('eval_lab.review') }}<select name="status"><option value="approved">{{ __('eval_lab.approve') }}</option><option value="excluded">{{ __('eval_lab.exclude') }}</option></select></label>
<label>{{ __('eval_lab.verdict') }}<select name="label"><option value="">{{ __('eval_lab.choose') }}</option>@foreach(\App\Services\EvaluationLab::VERDICTS as $v)<option value="{{ $v }}">{{ __('experience.verdict.'.$v) }}</option>@endforeach</select></label><label>{{ __('eval_lab.kind') }}<select name="kind"><option value="">{{ __('eval_lab.choose') }}</option>@foreach(\App\Services\EvaluationLab::KINDS as $kind)<option value="{{ $kind }}">{{ __('eval_lab.'.$kind) }}</option>@endforeach</select></label><label class="legal-check"><input type="checkbox" name="confirm" value="1" required><span>{{ __('eval_lab.review_confirm') }}</span></label><button class="btn btn--primary">{{ __('eval_lab.review') }}</button></form>
@else<form method="POST" action="{{ route('feedback.destroy',$item->id) }}">@csrf @method('DELETE')<label class="legal-check"><input name="confirm" value="1" type="checkbox" required><span>{{ __('eval_lab.confirm_delete') }}</span></label><button class="btn btn--ghost">{{ __('eval_lab.withdraw') }}</button></form>@endif
</article>@empty<p>{{ __('eval_lab.empty') }}</p>@endforelse{{ $items->links() }}</section>
@endsection

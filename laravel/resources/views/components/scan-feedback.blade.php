@props(['payload','rawAllowed'=>false])
<details class="result-section" data-feedback><summary>{{ __('eval_lab.feedback') }}</summary>
<form method="POST" action="{{ route('feedback.store') }}">@csrf<input type="hidden" name="feedback_payload" value="{{ $payload }}">
<label>{{ __('eval_lab.assessment') }}<select name="assessment" required><option value="">{{ __('eval_lab.choose') }}</option>@foreach(['correct','incorrect','unsure'] as $choice)<option value="{{ $choice }}">{{ __('eval_lab.'.$choice) }}</option>@endforeach</select></label>
<label>{{ __('eval_lab.expected') }}<select name="expected"><option value="">{{ __('eval_lab.choose') }}</option>@foreach(\App\Services\EvaluationLab::VERDICTS as $v)<option value="{{ $v }}">{{ __('eval_lab.expected_options.'.$v) }}</option>@endforeach</select></label>
<label class="legal-check"><input type="checkbox" name="consent" value="1" required><span>{{ __('eval_lab.feedback_consent') }}</span></label>
@if($rawAllowed)
<label class="legal-check"><input type="checkbox" name="store_raw" value="1"><span>{{ __('eval_lab.raw_consent') }}</span></label>
<label>{{ __('eval_lab.kind') }}<select name="kind"><option value="">{{ __('eval_lab.choose') }}</option><option value="synthetic">{{ __('eval_lab.synthetic') }}</option><option value="real">{{ __('eval_lab.real') }}</option></select></label>
<label class="legal-check"><input type="checkbox" name="content_permission" value="1"><span>{{ __('eval_lab.raw_permission') }}</span></label>
@endif
<button type="submit" class="btn btn--primary">{{ __('eval_lab.submit') }}</button></form>
<p><a href="{{ route('feedback.mine') }}">{{ __('eval_lab.mine') }}</a></p></details>

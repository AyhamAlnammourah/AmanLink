<section class="result-section"><h1>{{ __('eval_lab.title') }}</h1><p>{{ __('eval_lab.note') }}</p><p>{{ __('eval_lab.coverage') }}</p><p>{{ __('eval_lab.format') }}</p>
<a class="btn btn--ghost" href="{{ route('evaluation.v2.template') }}">{{ __('eval_lab.template') }}</a><a class="btn btn--ghost" href="{{ route('feedback.admin') }}">{{ __('eval_lab.admin') }}</a>
<form method="POST" enctype="multipart/form-data" action="{{ route('evaluation.v2.run') }}">@csrf<label for="dataset-v2">{{ __('eval_lab.upload') }}</label><input id="dataset-v2" name="dataset" type="file" accept=".csv,text/csv" required>
<label class="legal-check"><input name="consent" value="1" type="checkbox" required><span>{{ __('eval_lab.consent') }}</span></label><button class="btn btn--primary">{{ __('eval_lab.run') }}</button></form></section>
<h2>{{ __('eval_lab.legacy') }}</h2>

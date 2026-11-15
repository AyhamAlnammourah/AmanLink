<section><h2>{{ __('eval_lab.title') }}</h2><p>{{ __('eval_lab.note') }}</p><p>{{ __('eval_lab.coverage') }}</p><p>{{ __('eval_lab.format') }}</p>
<a href="{{ route('evaluation.v2.template') }}">{{ __('eval_lab.template') }}</a><a href="{{ route('feedback.admin') }}">{{ __('eval_lab.admin') }}</a>
<form method="POST" enctype="multipart/form-data" action="{{ route('evaluation.v2.run') }}">@csrf<x-file-picker id="dataset-v2" name="dataset" :label="__('eval_lab.upload')" :hint="__('interaction.upload.formats_csv')" accept=".csv,text/csv" :limit="1048576" required />
<label><input name="consent" value="1" type="checkbox" required><span>{{ __('eval_lab.consent') }}</span></label><button>{{ __('eval_lab.run') }}</button></form></section>
<h2>{{ __('eval_lab.legacy') }}</h2>

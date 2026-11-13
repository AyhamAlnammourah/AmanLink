@extends('layouts.app')
@section('title', __('directory.admin'))
@section('content')
<h1>{{ __('directory.admin') }}</h1><p>{{ __('directory.workflow') }}</p><a class="btn btn--primary" href="{{ route('directory.admin.create') }}">{{ __('directory.create') }}</a>
@foreach($entities as $entity)<article class="result-section"><h2>{{ $entity->name_en }} / {{ $entity->name_ar }}</h2><p>{{ __('directory.'.($entity->status==='verified'?'verified_status':$entity->status)) }}</p><a href="{{ route('directory.admin.edit',$entity) }}">{{ __('directory.edit') }}</a></article>@endforeach
{{ $entities->links() }}
<h2>{{ __('directory.open_reports') }}</h2>@foreach($reports as $report)<section class="result-section"><a href="{{ route('directory.admin.edit',$report->entity_id) }}">#{{ $report->entity_id }}</a> · {{ __('directory.'.$report->reason) }}<form method="POST" action="{{ route('directory.admin.report.resolve',$report->id) }}">@csrf @method('PUT')<input type="hidden" name="confirm" value="1"><button class="btn btn--ghost">{{ __('directory.resolve') }}</button></form></section>@endforeach
@endsection

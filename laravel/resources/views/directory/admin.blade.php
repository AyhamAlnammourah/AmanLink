@extends('layouts.app')
@section('title', __('directory.admin'))
@section('content')
<div class="interface-page">
<header class="interface-heading interface-heading--actions"><div><h1>{{ __('directory.admin') }}</h1><p>{{ __('directory.workflow') }}</p></div><a class="button button-primary" href="{{ route('directory.admin.create') }}">{{ __('directory.create') }}</a></header>
@foreach($entities as $entity)<article><h2><bdi>{{ app()->getLocale() === 'ar' ? $entity->name_ar : $entity->name_en }}</bdi></h2><p>{{ __('directory.'.($entity->status==='verified'?'verified_status':$entity->status)) }}</p><a href="{{ route('directory.admin.edit',$entity) }}">{{ __('directory.edit') }}</a></article>@endforeach
{{ $entities->links('pagination.links') }}
<h2>{{ __('directory.open_reports') }}</h2>@foreach($reports as $report)<section><a href="{{ route('directory.admin.edit',$report->entity_id) }}">#{{ $report->entity_id }}</a> · {{ __('directory.'.$report->reason) }}<form method="POST" action="{{ route('directory.admin.report.resolve',$report->id) }}">@csrf @method('PUT')<input type="hidden" name="confirm" value="1"><button>{{ __('directory.resolve') }}</button></form></section>@endforeach
</div>
@endsection

@extends('layouts.app')
@section('title', __('directory.title'))
@section('content')
<div lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale()==='ar'?'rtl':'ltr' }}">
<h1>{{ __('directory.title') }}</h1><p class="privacy-notice">{{ __('directory.disclaimer') }}</p>
<p><a href="{{ route('directory.index',[...$filters,'lang'=>'ar']) }}" lang="ar">العربية</a> · <a href="{{ route('directory.index',[...$filters,'lang'=>'en']) }}" lang="en">English</a></p>
<form method="GET" class="history-filters"><input type="hidden" name="lang" value="{{ app()->getLocale() }}">
<label>{{ __('directory.search') }}<input name="q" maxlength="100" value="{{ $filters['q'] ?? '' }}"></label>
<label>{{ __('directory.type') }}<select name="type"><option value="">{{ __('directory.all') }}</option>@foreach(\App\Services\Directory\DirectoryRecords::TYPES as $type)<option value="{{ $type }}" @selected(($filters['type'] ?? '')===$type)>{{ __('directory.'.$type) }}</option>@endforeach</select></label>
<label>{{ __('directory.country') }}<select name="country"><option value="">{{ __('directory.all') }}</option>@foreach($countries as $country)<option @selected(($filters['country'] ?? '')===$country)>{{ $country }}</option>@endforeach</select></label><button class="btn btn--primary">{{ __('directory.filter') }}</button></form>
@forelse($entities as $entity)
<article class="result-section"><h2>{{ app()->getLocale()==='ar'?$entity->name_ar:$entity->name_en }}</h2><p>{{ __('directory.'.$entity->type) }} · {{ $entity->country }} · {{ __('directory.'.$entity->scope) }}</p>
<p>{{ __('directory.last') }}: <time datetime="{{ $entity->verified_at->toIso8601String() }}">{{ $entity->verified_at->timezone('Asia/Amman')->format('Y-m-d H:i') }}</time> · Asia/Amman</p>
<a href="{{ $entity->source_url }}" rel="noreferrer">{{ __('directory.source') }}</a>
@foreach(['domains','phones','channels','notes'] as $group)
@if($entity->$group->isNotEmpty())<h3>{{ __('directory.'.$group) }}</h3><ul>@foreach($entity->$group as $row)
<li><bdi>{{ match($group){'domains'=>$row->domain,'phones'=>$row->number.' — '.$row->purpose,'channels'=>$row->value,default=>app()->getLocale()==='ar'?$row->note_ar:$row->note_en} }}</bdi> · <a href="{{ $row->source_url }}" rel="noreferrer">{{ __('directory.source') }}</a> · {{ __('directory.last') }}: {{ $row->verified_at->timezone('Asia/Amman')->format('Y-m-d') }}</li>
@endforeach</ul>@endif @endforeach
<details><summary>{{ __('directory.report') }}</summary><p>{{ __('directory.no_personal') }}</p><form method="POST" action="{{ route('directory.report',$entity->id) }}">@csrf
<label>{{ __('directory.reason') }}<select name="reason" required>@foreach(['wrong_domain','wrong_phone','wrong_channel','outdated','source_unavailable','other'] as $reason)<option value="{{ $reason }}">{{ __('directory.'.$reason) }}</option>@endforeach</select></label><button class="btn btn--ghost">{{ __('directory.report') }}</button></form></details>
</article>
@empty<p>{{ __('directory.empty') }}</p>@endforelse
{{ $entities->links() }}
</div>
@endsection

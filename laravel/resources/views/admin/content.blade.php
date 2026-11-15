@extends('layouts.app')
@section('title',__('product.content_title'))
@section('content')
<div class="interface-page">
<header class="interface-heading"><div><h1>{{ __('product.content_title') }}</h1><p>{{ __('product.identity_help') }}</p></div></header>
<section><form method="POST" action="{{ route('content.identity') }}">@csrf @method('PUT')@foreach(['controller_ar','controller_en','contact_email'] as $key)<div><label for="identity-{{ $key }}">{{ __('product.'.$key) }}</label><input id="identity-{{ $key }}" name="{{ $key }}" value="{{ $settings[$key]??'' }}" maxlength="{{ $key==='contact_email'?254:160 }}" type="{{ $key==='contact_email'?'email':'text' }}" dir="auto"></div>@endforeach<button>{{ __('product.save') }}</button></form></section>
<h2>{{ __('product.team') }}</h2>@forelse($team as $member)<section><form method="POST" action="{{ route('content.team.update',$member) }}">@csrf @method('PUT')@include('admin.team-fields',['member'=>$member])</form><details><summary>{{ __('product.delete') }}</summary><form method="POST" action="{{ route('content.team.delete',$member) }}">@csrf @method('DELETE')<label><input type="checkbox" name="confirm" value="1" required>{{ __('product.confirm_delete') }}</label><button>{{ __('product.delete') }}</button></form></details></section>@empty<p>{{ __('product.content_empty') }}</p>@endforelse
<details><summary>{{ __('product.add_member') }}</summary><form method="POST" action="{{ route('content.team.store') }}">@csrf @include('admin.team-fields',['member'=>null])</form></details>
</div>
@endsection

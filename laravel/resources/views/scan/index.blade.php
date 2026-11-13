@extends('layouts.app')
@section('title',__('product.scan_now'))
@section('content')
<header class="page-heading"><div><span class="eyebrow">{{ __('product.scan_now') }}</span><h1>{{ __('product.workspace_title') }}</h1><p>{{ __('product.workspace_intro') }}</p></div></header>
<x-smart-entry id="workspace-smart" />
<details class="result-section"><summary>{{ __('product.specialist') }}</summary><x-scan-cards :types="$scanTypes" /></details>
<p><a href="{{ route('scan.history') }}">{{ __('product.history') }}</a> · <a href="{{ route('safety.index') }}">{{ __('product.help') }}</a></p>
@endsection

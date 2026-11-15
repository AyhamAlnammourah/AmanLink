@extends('layouts.app')
@section('title',__('smart.title'))
@section('content')<div class="interface-page scan-shell">
    <header class="interface-heading">
        <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
    </header>
    <x-smart-entry standalone />
</div>@endsection

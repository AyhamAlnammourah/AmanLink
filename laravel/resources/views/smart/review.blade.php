@extends('layouts.app')
@section('title',__('smart.title'))
@section('content')
<section class="result-section"><h1>{{ __('smart.detected',['type'=>$detection['type_label'],'scanner'=>$detection['scanner_label']]) }}</h1>
@if($requires_choice)<p>{{ __('smart.ambiguous') }}</p>@endif
@isset($detection['confidence'])<p>{{ __('smart.confidence') }}: {{ __('smart.confidence_values.'.$detection['confidence']) }}. {{ __('smart.confidence_note') }}</p><ul>@foreach($detection['evidence'] as $e)<li>{{ $e['explanation'][app()->getLocale()] }} <small>{{ $e['source'] }}</small></li>@endforeach</ul>@endisset
<form method="POST" enctype="multipart/form-data" action="{{ route('smart.run') }}" autocomplete="off">@csrf
<input type="hidden" name="auto_receipt" value="{{ $auto_receipt }}"><label for="review-text">{{ __('smart.input') }}</label><textarea name="text" id="review-text" rows="4" dir="auto" readonly>{{ $text }}</textarea>
@if($needsFile)<label>{{ __('smart.review_file') }}<input name="file" type="file" required></label>@endif
<fieldset><legend>{{ __('smart.override') }}</legend>@foreach($detection['alternatives'] as $alt)<label class="legal-check"><input type="radio" name="scanner_override" value="{{ $alt }}" required @checked(!$requires_choice && $alt===$detection['routed_scanner'])><span>{{ __('smart.scanners.'.$alt) }}</span></label>@endforeach</fieldset>
<label class="legal-check"><input type="checkbox" name="confirmed" value="1" required><span>{{ __('smart.confirmed') }}</span></label>
<label class="legal-check"><input type="checkbox" name="consent" value="1"><span>{{ __('smart.providers') }}</span></label>
<label class="legal-check"><input type="checkbox" name="dns_consent" value="1"><span>{{ __('smart.dns') }}</span></label>
@if(in_array('breach',$detection['alternatives'],true))<p>{{ __('smart.breach_question') }}</p><label class="legal-check"><input type="checkbox" name="breach_consent" value="1"><span>{{ __('smart.breach_permission') }}</span></label>@endif
@if(in_array('domain',$detection['alternatives'],true))<label class="legal-check"><input type="checkbox" name="lookup_consent" value="1"><span>{{ __('smart.registration_permission') }}</span></label>@endif
<button type="submit" class="btn btn--primary">{{ __('smart.continue') }}</button></form></section>
@endsection

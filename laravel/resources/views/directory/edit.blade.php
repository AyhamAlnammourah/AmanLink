@extends('layouts.app')
@section('title', __('directory.admin'))
@section('content')
<h1>{{ __('directory.admin') }}</h1><p>{{ __('directory.workflow') }}</p><p>{{ __('directory.status') }}: {{ __('directory.'.($entity->status==='verified'?'verified_status':($entity->status ?? 'draft'))) }}</p>
<form method="POST" action="{{ $entity->exists?route('directory.admin.update',$entity):route('directory.admin.store') }}" class="result-section">@csrf @if($entity->exists) @method('PUT') @endif
@foreach(['name_ar','name_en','country','source_url'] as $field)<div class="form-group"><label>{{ __('directory.'.$field) }}<input name="{{ $field }}" value="{{ old($field,$entity->$field) }}" maxlength="{{ $field==='source_url'?1000:100 }}" @if($field!=='source_url') required @endif></label></div>@endforeach
@foreach(['type'=>\App\Services\Directory\DirectoryRecords::TYPES,'scope'=>['local','global'],'source_kind'=>['official_site','fraud_warning','cbj_licensed_banks']] as $field=>$options)<label>{{ __('directory.'.$field) }}<select name="{{ $field }}">@foreach($options as $option)<option value="{{ $option }}" @selected($entity->$field===$option)>{{ __('directory.'.$option) }}</option>@endforeach</select></label>@endforeach
<button class="btn btn--primary">{{ __('directory.save') }}</button></form>
@if($entity->exists)
@foreach(['domains'=>['domain','kind','source_url'],'phones'=>['number','purpose','source_url'],'channels'=>['kind','value','source_url'],'notes'=>['note_ar','note_en','source_url']] as $group=>$fields)
<section class="result-section"><h2>{{ __('directory.'.$group) }}</h2>
@foreach($entity->$group as $row)<article><p>{{ implode(' · ',array_map(fn($field)=>(string)$row->$field,$fields)) }} · {{ __('directory.'.($row->status==='verified'?'verified_status':$row->status)) }}</p>
@if($group==='domains' && $row->checked_at)<p>{{ $row->checked_at->timezone('Asia/Amman')->format('Y-m-d H:i') }} · {{ __('directory.'.($row->check_status==='ok'?'health_ok':'needs_review')) }}</p><details><summary>{{ __('directory.health') }}</summary><pre dir="ltr" style="white-space:pre-wrap;overflow-wrap:anywhere">{{ json_encode($row->check_metadata,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES) }}</pre></details>@endif
<a href="{{ route('directory.admin.edit',[$entity,'kind'=>$group,'row'=>$row->id]) }}">{{ __('directory.edit') }}</a>
<form method="POST" action="{{ route('directory.admin.child.delete',[$entity,$group,$row->id]) }}">@csrf @method('DELETE')<label><input type="checkbox" name="confirm" value="1" required>{{ __('directory.confirm_delete') }}</label><button>{{ __('directory.delete') }}</button></form></article>@endforeach
<form method="POST" action="{{ route('directory.admin.child',[$entity,$group]) }}">@csrf
@if($editingKind===$group && $editing)<input type="hidden" name="row_id" value="{{ $editing->id }}">@endif
@foreach($fields as $field)<div class="form-group"><label>{{ __('directory.'.$field) }}
@if($field==='kind')<select name="kind">@foreach($group==='domains'?['website','app','email','short']:['website','email','phone'] as $option)<option value="{{ $option }}" @selected($editingKind===$group && $editing?->kind===$option)>{{ __('directory.'.$option) }}</option>@endforeach</select>
@else<input name="{{ $field }}" value="{{ $editingKind===$group?$editing?->$field:'' }}" maxlength="1000" required>@endif
</label></div>@endforeach<button class="btn btn--ghost">{{ __('directory.add') }}</button></form></section>
@endforeach
<form method="POST" action="{{ route('directory.admin.verify',$entity) }}" class="result-section">@csrf
@foreach(['confirm_source'=>'attest_source','confirm_public'=>'attest_public','confirm_health'=>'attest_health'] as $field=>$key)<label class="consent-label"><input type="checkbox" name="{{ $field }}" value="1" required>{{ __('directory.'.$key) }}</label>@endforeach<button class="btn btn--primary">{{ __('directory.verify') }}</button></form>
<form method="POST" action="{{ route('directory.admin.destroy',$entity) }}">@csrf @method('DELETE')<label><input type="checkbox" name="confirm" value="1" required>{{ __('directory.confirm_delete') }}</label><button class="btn btn--ghost">{{ __('directory.delete') }}</button></form>
@endif
@endsection

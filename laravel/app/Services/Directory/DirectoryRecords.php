<?php
namespace App\Services\Directory;

use App\Models\{Entity,EntityDomain,EntityPhone,EntityReportingChannel,EntityNote,User};
use Illuminate\Support\Facades\{DB,Validator};
use Illuminate\Validation\ValidationException;

final class DirectoryRecords
{
    public const TYPES = ['bank','telecom','delivery','government','payment','ecommerce','other'];
    public const CHILDREN = ['domains'=>EntityDomain::class,'phones'=>EntityPhone::class,'channels'=>EntityReportingChannel::class,'notes'=>EntityNote::class];
    public function saveEntity(array $input, ?Entity $entity = null): Entity
    {
        $v = $this->validate($input, ['name_ar'=>'required|string|max:100','name_en'=>'required|string|max:100',
            'type'=>'required|in:'.implode(',',self::TYPES),'country'=>'required|regex:/^[A-Z]{2}$/D',
            'scope'=>'required|in:local,global','source_url'=>'nullable|url:https|max:1000',
            'source_kind'=>'required|in:official_site,fraud_warning,cbj_licensed_banks']);
        if (!empty($v['source_url'])) $this->source($v['source_url']);
        $entity ??= new Entity();
        $entity->fill([...$v,'status'=>'draft','verified_at'=>null,'verified_by'=>null])->save();
        return $entity;
    }
    public function saveChild(Entity $entity, string $kind, array $input, ?int $id = null)
    {
        abort_unless(isset(self::CHILDREN[$kind]),404);
        $rules = match ($kind) {
            'domains'=>['domain'=>'required|regex:/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9-]{2,63}$/D|max:253','kind'=>'required|in:website,app,email,short'],
            'phones'=>['number'=>'required|regex:/^\+?[0-9]{3,15}$/D','purpose'=>'required|string|max:100'],
            'channels'=>['kind'=>'required|in:website,email,phone','value'=>'required|string|max:1000'],
            default=>['note_ar'=>'required|string|max:1000','note_en'=>'required|string|max:1000'],
        };
        if(in_array($kind,['domains','phones'],true)) {
            $field=$kind==='domains'?'domain':'number';
            $rules[$field]=explode('|',$rules[$field]);
            $rules[$field][]=\Illuminate\Validation\Rule::unique($kind==='domains'?'entity_domains':'entity_phones',$field)->where('entity_id',$entity->id)->ignore($id);
        }
        $v = $this->validate($input, [...$rules, 'source_url'=>'required|url:https|max:1000']);
        $this->source($v['source_url']);
        if ($kind==='domains' && filter_var($v['domain'],FILTER_VALIDATE_IP)) $this->invalid();
        if ($kind === 'channels') {
            $valid = match($v['kind']) { 'website'=>filter_var($v['value'],FILTER_VALIDATE_URL) && str_starts_with($v['value'],'https://'),
                'email'=>filter_var($v['value'],FILTER_VALIDATE_EMAIL), 'phone'=>preg_match('/^\+?[0-9]{3,15}$/D',$v['value']) };
            if (!$valid) $this->invalid();
            if ($v['kind']==='website') $this->source($v['value']);
        }
        return DB::transaction(function () use ($entity,$kind,$id,$v) {
            $class=self::CHILDREN[$kind];
            $row=$id ? $class::where('entity_id',$entity->id)->findOrFail($id) : new $class(['entity_id'=>$entity->id]);
            $row->fill([...$v,'status'=>'draft','verified_at'=>null,'verified_by'=>null]);
            if ($kind==='domains') $row->allow_health_checks=false;
            $row->save(); $this->invalidate($entity); return $row;
        });
    }
    public function verify(Entity $entity, User $actor): void
    {
        if (!$actor->isAdmin()) $this->invalid();
        if (str_contains($entity->name_en,'TODO-VERIFY') || str_contains($entity->name_ar,'مسودة') || !$entity->source_url) $this->invalid();
        $this->source($entity->source_url);
        $rows=collect(); foreach(array_keys(self::CHILDREN) as $kind) $rows=$rows->concat($entity->$kind()->get());
        if (!$entity->domains()->exists()) $this->invalid();
        foreach ($rows as $row) $this->source($row->source_url);
        if ($entity->source_kind==='cbj_licensed_banks') {
            if ($entity->type!=='bank' || !in_array(strtolower(parse_url($entity->source_url,PHP_URL_HOST)),['cbj.gov.jo','www.cbj.gov.jo'])) $this->invalid();
        }
        $domains=$entity->domains()->pluck('domain')->all();
        foreach ([$entity,...$rows->all()] as $row) {
            $host=strtolower(parse_url($row->source_url,PHP_URL_HOST));
            $firstParty=collect($domains)->contains(fn($d)=>$host===$d || $host==='www.'.$d || 'www.'.$host===$d);
            $cbj=$entity->type==='bank' && in_array($host,['cbj.gov.jo','www.cbj.gov.jo'])
                && str_ends_with(strtolower(parse_url($row->source_url,PHP_URL_PATH) ?: ''),'/bankingsectorguide');
            if (!$firstParty && !$cbj) $this->invalid();
        }
        DB::transaction(function () use ($entity,$actor,$rows) {
            foreach($rows as $row) $row->forceFill(['status'=>'verified','verified_at'=>now(),'verified_by'=>$actor->id,
                ...($row instanceof EntityDomain ? ['allow_health_checks'=>true,'baseline_sha256'=>null] : [])])->save();
            $entity->forceFill(['status'=>'verified','verified_at'=>now(),'verified_by'=>$actor->id])->save();
        });
    }
    public function deleteChild(Entity $entity,string $kind,int $id): void
    {
        abort_unless(isset(self::CHILDREN[$kind]),404);
        DB::transaction(function () use ($entity,$kind,$id) { $class=self::CHILDREN[$kind]; $class::where('entity_id',$entity->id)->findOrFail($id)->delete(); $this->invalidate($entity); });
    }
    public function deleteEntity(Entity $entity): void { $entity->delete(); }
    public function retire(Entity $entity): void { $entity->update(['status'=>'retired']); }
    public function invalidate(Entity $entity): void { $entity->update(['status'=>'needs_review','verified_at'=>null,'verified_by'=>null]); }
    private function source(string $url): void
    {
        $host=parse_url($url,PHP_URL_HOST);
        if (!str_starts_with($url,'https://') || !$host || filter_var($host,FILTER_VALIDATE_IP)
            || !str_contains($host,'.') || parse_url($url,PHP_URL_USER) || parse_url($url,PHP_URL_PASS)
            || parse_url($url,PHP_URL_QUERY) || parse_url($url,PHP_URL_FRAGMENT)) $this->invalid();
    }
    private function validate(array $input,array $rules): array
    {
        return Validator::make($input,$rules,array_fill_keys(array_map(fn($key)=>$key.'.*',array_keys($rules)),__('directory.invalid')))->validate();
    }
    private function invalid(): never { throw ValidationException::withMessages(['directory'=>__('directory.invalid')]); }
}

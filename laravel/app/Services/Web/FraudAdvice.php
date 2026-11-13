<?php
namespace App\Services\Web;
use App\Models\Entity;
final class FraudAdvice
{
    public function banks()
    {
        return Entity::published()->where('type','bank')->orderBy('name_en')->get(['id','name_ar','name_en']);
    }
    public function forResult(array $result,?int $bankId=null): array
    {
        $sectors=$result['details']['local_packs']['sectors'] ?? $result['details']['entity_sectors'] ?? [];
        $sectors[]=$result['details']['entity_sector'] ?? '';
        foreach($result['evidence'] ?? $result['details']['evidence'] ?? [] as $signal) {
            foreach(['bank','telecom','government'] as $sector) if(($signal['signal'] ?? '')===$sector.'_claim') $sectors[]=$sector;
        }
        $hosts=array_filter([$result['details']['host'] ?? '',$result['details']['registered_domain'] ?? '',$result['details']['from_domain'] ?? '']);
        foreach($result['details']['links'] ?? [] as $link) if(!empty($link['host'])) $hosts[]=$link['host'];
        foreach($result['details']['codes'] ?? [] as $code) if(!empty($code['details']['host'])) $hosts[]=$code['details']['host'];
        if($hosts) foreach(Entity::published()->whereIn('type',['bank','government','telecom'])->with('domains')->get() as $entity) {
            foreach($entity->domains->where('status','verified')->whereNotNull('verified_at')->whereNotNull('verified_by') as $domain) {
                foreach($hosts as $host) if($host===$domain->domain || str_ends_with($host,'.'.$domain->domain)) $sectors[]=$entity->type;
            }
        }
        $banks=[];
        if($bankId) {
            $bank=Entity::published()->where('type','bank')->with(['phones'=>fn($q)=>$q->where('status','verified')->whereNotNull('verified_at')->whereNotNull('verified_by')])->find($bankId);
            if($bank) foreach($bank->phones as $phone) $banks[]=['name'=>app()->getLocale()==='ar'?$bank->name_ar:$bank->name_en,'number'=>$phone->number,'source_url'=>$phone->source_url,'verified_at'=>$phone->verified_at->toIso8601String()];
        }
        $reporting=[];
        foreach(['report-trc','report-psd'] as $key) {
            $entity=Entity::published()->where('seed_key',$key)->where('verified_at','>=',now()->subDays(90))
                ->with(['channels'=>fn($q)=>$q->where('status','verified')->whereNotNull('verified_by')->where('verified_at','>=',now()->subDays(90))])->first();
            if($entity) foreach($entity->channels as $channel) $reporting[]=['name'=>app()->getLocale()==='ar'?$entity->name_ar:$entity->name_en,
                'kind'=>$channel->kind,'value'=>$channel->value,'source_url'=>$channel->source_url,'verified_at'=>$channel->verified_at->toIso8601String()];
        }
        $level=$result['threat_level'] ?? 'use_caution';
        $step=$level;
        if($level==='potential_threat') $step=match($result['scan_type'] ?? '') {
            'file'=>'file','breach'=>'breach','link','qr','domain'=>'link',default=>$level
        };
        return ['show_banner'=>(bool)array_intersect($sectors,['bank','government','telecom']),
            'steps'=>[__('fraud.steps.'.$step),__('fraud.steps.evidence')],
            'banks'=>$banks,'reporting'=>$reporting,'psd_available'=>Entity::published()->where('seed_key','report-psd')->where('verified_at','>=',now()->subDays(90))->whereHas('channels',fn($q)=>$q->where('status','verified')->whereNotNull('verified_by')->where('verified_at','>=',now()->subDays(90)))->exists(),
            'money_lost'=>(bool)($result['details']['money_lost'] ?? false)];
    }
}

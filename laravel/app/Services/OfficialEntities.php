<?php
namespace App\Services;
use App\Models\Entity;
use Illuminate\Support\Facades\Schema;
final class OfficialEntities
{
    public function snapshot(): array
    {
        if(!Schema::hasTable('entities')) return ['status'=>'absent','entities'=>[]];
        $output=[]; $limited=false;
        foreach(Entity::published()->with(['domains','phones'])->orderBy('id')->limit(65)->get() as $entity) {
            if($entity->domains->where('status','verified')->count()>20 || $entity->phones->where('status','verified')->count()>20) $limited=true;
            $domains=$entity->domains->where('status','verified')->whereNotNull('verified_at')->whereNotNull('verified_by')->pluck('domain')->take(20)->all();
            if(!$domains) continue;
            if(strlen($entity->source_url)>500) { $limited=true; continue; }
            $phones=$entity->phones->where('status','verified')->whereNotNull('verified_at')->whereNotNull('verified_by')->pluck('number')->take(20)->all();
            $aliases=array_values(array_filter([$entity->name_en,$entity->name_ar],fn($name)=>mb_strlen($name)>=2));
            $item=['name'=>$entity->name_en,'aliases'=>$aliases, 'official_domains'=>$domains,
                'official_phones'=>$phones,'verified_at'=>$entity->verified_at->toIso8601String(),'source'=>$entity->source_url];
            if(count($output)>=64 || strlen(base64_encode(json_encode(['status'=>'available','entities'=>[...$output,$item]])))>15500){$limited=true;break;}
            $output[]=$item;
        }
        return ['status'=>'available','entities'=>$output,'coverage_limited'=>$limited];
    }
}

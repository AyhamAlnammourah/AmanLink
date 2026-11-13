<?php
namespace App\Services\Mobile;
use App\Services\TechnicalResponse;

/** Normal mobile projection. No expert sections, raw JSON, weights or signed web captures. */
final class MobileScanResult {
    public function make(array $r):array {
        $d=$r['details'];$type=$r['scan_type'];$level=$r['threat_level'];
        $statuses=[$d['analysis_status']??null,$d['lookup_status']??null,$d['inspection_status']??null,$d['email_metadata']['analysis_status']??null,$d['gemini']['status']??null];
        foreach($d['reputation_checks']??[] as $check)$statuses[]=$check['status']??null;
        // Legacy link responses list requested providers but do not establish their
        // individual availability. Never turn that absence of coverage into success.
        $unreportedLinkCoverage=$type==='link'&&!empty($d['external_apis_used']);
        $incomplete=$unreportedLinkCoverage||(bool)array_intersect($statuses,['inconclusive','unavailable','partial','consent_required']);
        $available=($d['verdict_available']??true)!==false&&(!$incomplete||$level==='potential_threat');
        // Registration age/data alone cannot establish a security verdict.
        if($type==='domain')$available=false;
        $summary=$incomplete?($available?'partial_warning':'incomplete'):($available?$level:'incomplete');
        $action=!$available?'incomplete':($level==='potential_threat'?$type:'verify');
        $out=['scanner'=>$type,'availability'=>$incomplete?($available?'partial':'inconclusive'):'complete','verdict_available'=>$available,'verdict'=>$available?$level:null,
            'summary'=>ApiResponse::text('experience.summary.'.$summary),'recommended_action'=>ApiResponse::text('experience.action.'.$action),'guidance'=>ApiResponse::text('api.guidance'),'evidence'=>[],'evidence_omitted'=>0,'qr_urls'=>[]];
        if($type==='domain'&&!$incomplete){$out['summary']=ApiResponse::text('domain.available');$out['recommended_action']=ApiResponse::text('domain.guidance');}
        foreach($r['evidence']??$d['evidence']??[] as $e){
            $signal=$e['signal']??$e['id']??null;$ex=$e['explanation']??[];
            if(count($out['evidence'])>=3||!is_string($signal)||!is_string($e['source']??null)||!is_string($ex['ar']??null)||!is_string($ex['en']??null)){$out['evidence_omitted']++;continue;}
            $out['evidence'][]=['signal'=>mb_substr($signal,0,100),'explanation'=>['ar'=>mb_substr($ex['ar'],0,1000),'en'=>mb_substr($ex['en'],0,1000)],'source'=>mb_substr($e['source'],0,300)];
        }
        if($type==='qr')foreach($d['codes']??[$r] as $code){
            $url=$code['details']['full_url']??null;
            if(is_string($url)&&strlen($url)<=8192)$out['qr_urls'][]=$url;
            foreach($code['details']['contact_urls']??[] as $item)if(is_string($item['full_url']??null))$out['qr_urls'][]=mb_substr($item['full_url'],0,8192);
        }
        $out['qr_urls']=array_slice(array_values(array_unique($out['qr_urls'])),0,10);
        if($type==='breach'){
            $out['attribution']='Have I Been Pwned — https://haveibeenpwned.com/ — CC BY 4.0';$out['breach_count']=$d['breach_count']??null;$out['breaches']=[];
            foreach(array_slice($d['breaches']??[],0,20) as $b)$out['breaches'][]=array_intersect_key($b,array_flip(['name','date','data_classes']));
        }
        return TechnicalResponse::redact($out);
    }
}

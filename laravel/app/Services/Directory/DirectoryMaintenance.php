<?php
namespace App\Services\Directory;
use App\Models\EntityDomain;
use App\Services\EngineClient;
final class DirectoryMaintenance
{
    public function __construct(private EngineClient $engine) {}
    public function run(): array
    {
        $counts=['checked'=>0,'review'=>0];
        EntityDomain::where('status','verified')->whereNotNull('verified_at')->whereNotNull('verified_by')->where('allow_health_checks',true)->whereHas('entity',fn($q)=>$q->published())->with('entity')->chunkById(50,function($rows) use (&$counts) {
            foreach($rows as $row) {
                $allowed=$row->entity->domains()->where('status','verified')->pluck('domain')->take(20)->all();
                try {
                    $response=$this->engine->request()->timeout(65)->post($this->engine->url('internal/directory/check-domain'),['domain'=>$row->domain,'allowed_domains'=>$allowed]);
                    $data=$response->json();
                    if (!$response->successful() || !is_array($data) || !in_array($data['status'] ?? '',['ok','review'],true)) throw new \RuntimeException();
                } catch (\Throwable) { $data=['status'=>'review','reason'=>'unavailable']; }
                $hosts=array_values(array_filter($data['hosts'] ?? [],fn($h)=>is_string($h) && preg_match('/^[a-z0-9.-]{1,253}$/D',$h)));
                $metadata=['reason'=>in_array($data['reason'] ?? '',['resolved','dns_unavailable','blocked_address','redirect_changed','http_error','timeout','unavailable','invalid'],true)?$data['reason']:'unavailable',
                    'hosts'=>array_slice($hosts,0,5),'http_status'=>(int)($data['http_status'] ?? 0)];
                if (is_string($data['path_sha256'] ?? null) && preg_match('/^[a-f0-9]{64}$/D',$data['path_sha256'])) $metadata['path_sha256']=$data['path_sha256'];
                $digest=hash('sha256',json_encode($metadata));
                $review=$data['status']!=='ok' || ($row->baseline_sha256 && !hash_equals($row->baseline_sha256,$digest));
                $row->forceFill(['checked_at'=>now(),'check_status'=>$review?'needs_review':'ok','check_metadata'=>$metadata,
                    'baseline_sha256'=>$row->baseline_sha256 ?? ($review?null:$digest), ...($review?['status'=>'needs_review']:[])])->save();
                if($review) { $row->entity->update(['status'=>'needs_review']); $counts['review']++; }
                $counts['checked']++;
            }
        });
        return $counts;
    }
}

<?php
namespace App\Services\Mobile;
use App\Models\{User,MobileDevice,MobileReport};
use App\Services\Web\ConsentLedger;
use Illuminate\Support\Facades\DB;
use Illuminate\Database\QueryException;

final class MobileData {
    public function me(User $u):array {
        $photo=$u->google_avatar_url;if($photo)$photo=preg_split('/[?#]/',$photo,2)[0];
        $start=now('Asia/Amman')->startOfDay()->utc();
        $used=DB::table('scan_usages')->where('user_id',$u->id)->where('created_at','>=',$start)->whereIn('status',['reserved','completed'])->count();
        return ['id'=>$u->id,'name'=>$u->name,'email'=>$u->email,'avatar_url'=>$photo,'created_at'=>$u->created_at->tz('Asia/Amman')->toIso8601String(),
            'credits'=>$u->scan_credits,'daily_limit'=>$u->daily_scan_limit,'daily_used'=>$used,'daily_remaining'=>max(0,$u->daily_scan_limit-$used),
            'daily_reset_at'=>now('Asia/Amman')->addDay()->startOfDay()->toIso8601String(),'timezone'=>'Asia/Amman','view_mode'=>'normal'];
    }
    public function history(User $u):array {
        $page=$u->scanResults()->latest('id')->paginate(20,['id','scan_type','threat_level','created_at']);
        return ['items'=>$page->map(fn($r)=>['id'=>$r->id,'scanner'=>$r->scan_type,'recorded_verdict'=>$r->threat_level,'created_at'=>$r->created_at->tz('Asia/Amman')->toIso8601String()])->all(),'page'=>$page->currentPage(),'last_page'=>$page->lastPage(),'total'=>$page->total()];
    }
    public function devices(User $u):array {return MobileDevice::where('user_id',$u->id)->latest('id')->get(['id','platform','provider','updated_at'])->map(fn($r)=>['id'=>$r->id,'platform'=>$r->platform,'provider'=>$r->provider,'updated_at'=>$r->updated_at->tz('Asia/Amman')->toIso8601String()])->all();}
    public function tokens(User $u):array {return $u->tokens()->get(['id','name','created_at','last_used_at','expires_at'])->map(fn($t)=>['id'=>$t->id,'name'=>$t->name,'created_at'=>$t->created_at->tz('Asia/Amman')->toIso8601String(),'last_used_at'=>$t->last_used_at?->tz('Asia/Amman')->toIso8601String(),'expires_at'=>$t->expires_at?->tz('Asia/Amman')->toIso8601String()])->all();}
    public function register(User $u,array $v):array {
        $token=$u->currentAccessToken();
        if($token->name!=='mobile-'.$v['platform']||($v['platform']==='android'&&$v['provider']!=='fcm'))throw new ApiProblem('validation_failed',422);
        try {return DB::transaction(function()use($u,$v,$token){
            User::whereKey($u->id)->lockForUpdate()->firstOrFail();
            $hash=hash('sha256',$v['push_token']);
            $existing=MobileDevice::where('token_hash',$hash)->first();
            if($existing&&($existing->user_id!==$u->id||$existing->personal_access_token_id!==$token->id))throw new ApiProblem('device_conflict',409);
            app(ConsentLedger::class)->record($u,'mobile.push',true);
            $row=MobileDevice::updateOrCreate(['personal_access_token_id'=>$token->id],['user_id'=>$u->id,'platform'=>$v['platform'],'provider'=>$v['provider'],'push_token'=>$v['push_token'],'token_hash'=>$hash]);
            return ['id'=>$row->id,'platform'=>$row->platform,'provider'=>$row->provider];
        });}catch(QueryException $e){throw new ApiProblem(in_array($e->getCode(),['23000','23505'],true)?'device_conflict':'unavailable',in_array($e->getCode(),['23000','23505'],true)?409:503);}
    }
    public function removeDevice(User $u,int $id):void {DB::transaction(function()use($u,$id){$row=MobileDevice::where('user_id',$u->id)->findOrFail($id);app(ConsentLedger::class)->record($u,'mobile.push',false);$row->delete();});}
    public function reports(User $u):array {
        $p=MobileReport::where('user_id',$u->id)->latest('id')->paginate(20,['id','scan_result_id','category','expected_verdict','status','created_at']);
        return ['items'=>$p->map(fn($r)=>['id'=>$r->id,'scan_id'=>$r->scan_result_id,'category'=>$r->category,'expected_verdict'=>$r->expected_verdict,'status'=>$r->status,'created_at'=>$r->created_at->tz('Asia/Amman')->toIso8601String()])->all(),'page'=>$p->currentPage(),'last_page'=>$p->lastPage(),'total'=>$p->total()];
    }
    public function report(User $u,array $v):array {
        return DB::transaction(function()use($u,$v){
            User::whereKey($u->id)->lockForUpdate()->firstOrFail();
            $scan=$u->scanResults()->findOrFail($v['scan_id']);
            if(MobileReport::where('user_id',$u->id)->count()>=100)throw new ApiProblem('report_limit',429);
            app(ConsentLedger::class)->record($u,'mobile.report',true);
            $row=MobileReport::firstOrCreate(['user_id'=>$u->id,'scan_result_id'=>$scan->id,'category'=>$v['category']],['expected_verdict'=>$v['expected_verdict']??null,'status'=>'pending']);
            return ['id'=>$row->id,'scan_id'=>$row->scan_result_id,'category'=>$row->category,'expected_verdict'=>$row->expected_verdict,'status'=>$row->status];
        });
    }
}

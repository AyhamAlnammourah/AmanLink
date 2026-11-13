<?php
namespace App\Http\Controllers\Api\V1;
use App\Http\Controllers\Controller;
use App\Http\Requests\MobileScanRequest;
use App\Services\Mobile\{ApiResponse,GoogleIdToken,MobileAccounts,MobileData,MobileScans};
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;

final class MobileController extends Controller {
    public function login(Request $r,GoogleIdToken $google,MobileAccounts $accounts){
        $v=$r->validate(['id_token'=>'required|string|max:12000','platform'=>'required|in:android,ios']);
        return ApiResponse::data($accounts->login($google->verify($v['id_token'],$v['platform']),$v['platform']));
    }
    public function me(Request $r,MobileData $data){return ApiResponse::data($data->me($r->user()));}
    public function history(Request $r,MobileData $data){$r->validate(['page'=>'nullable|integer|min:1|max:100000']);return ApiResponse::data($data->history($r->user()));}
    public function scan(MobileScanRequest $r,string $scanner,MobileScans $scans){return ApiResponse::data($scans->run($scanner,$r->validated(),$r->user()));}
    public function logout(Request $r){$r->user()->currentAccessToken()->delete();return ApiResponse::data(['revoked'=>true]);}
    public function tokens(Request $r,MobileData $data){return ApiResponse::data($data->tokens($r->user()));}
    public function revoke(Request $r,int $token){$r->user()->tokens()->findOrFail($token)->delete();return ApiResponse::data(['revoked'=>true]);}
    public function devices(Request $r,MobileData $data){return ApiResponse::data($data->devices($r->user()));}
    public function register(Request $r,MobileData $data){$v=$r->validate(['platform'=>'required|in:android,ios','provider'=>'required|in:fcm,apns','push_token'=>['required','string','min:16','max:4096','regex:/^[A-Za-z0-9_:.-]+$/D'],'consent'=>'accepted']);return ApiResponse::data($data->register($r->user(),$v),201);}
    public function remove(Request $r,int $device,MobileData $data){$data->removeDevice($r->user(),$device);return ApiResponse::data(['removed'=>true]);}
    public function reports(Request $r,MobileData $data){$r->validate(['page'=>'nullable|integer|min:1|max:100000']);return ApiResponse::data($data->reports($r->user()));}
    public function report(Request $r,MobileData $data){$v=$r->validate(['scan_id'=>'required|integer|min:1','category'=>'required|in:phishing,scam,incorrect_verdict,other','expected_verdict'=>['nullable',Rule::in(['potential_threat','use_caution','no_warning'])],'consent'=>'accepted']);return ApiResponse::data($data->report($r->user(),$v),201);}
}

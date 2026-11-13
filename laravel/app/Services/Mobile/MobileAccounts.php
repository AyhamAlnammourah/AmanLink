<?php
namespace App\Services\Mobile;

use App\Models\User;
use Illuminate\Support\Facades\DB;
use Illuminate\Database\QueryException;

final class MobileAccounts {
    public const ABILITIES=['mobile','profile','scan','history','devices','reports','logout'];

    public function login(array $identity,string $platform):array {
        try {return DB::transaction(function()use($identity,$platform){
            $binding=DB::table('mobile_google_identities')->where('subject',$identity['sub'])->first();
            $user=$binding?User::withTrashed()->lockForUpdate()->find($binding->user_id):User::withTrashed()->where('provider','google')->where('provider_id',$identity['sub'])->lockForUpdate()->first();
            $emailOwner=User::withTrashed()->whereRaw('LOWER(email) = ?',[$identity['email']])->first();
            if($emailOwner&&(!$user||$emailOwner->id!==$user->id))throw new ApiProblem('account_conflict',409);
            if($user&&($user->trashed()||$user->is_suspended))throw new ApiProblem('inactive_account',403);
            if(!$user)$user=User::create(['name'=>$identity['name']?:$identity['email'],'email'=>$identity['email'],'provider'=>'google','provider_id'=>$identity['sub']]);
            if(!$binding)DB::table('mobile_google_identities')->insert(['subject'=>$identity['sub'],'user_id'=>$user->id]);
            $avatar=new User(['provider'=>'google','avatar'=>$identity['picture']]);
            $user->forceFill(['email'=>$identity['email'],'email_verified_at'=>$user->email_verified_at??now(),'name'=>$identity['name']?:$user->name,'avatar'=>$avatar->google_avatar_url])->save();
            $user->tokens()->whereNotNull('expires_at')->where('expires_at','<=',now())->delete();
            if($user->tokens()->count()>=config('mobile.max_tokens'))throw new ApiProblem('token_limit',429);
            $expires=now()->addDays(min(30,max(1,(int)config('mobile.token_days'))));
            $new=$user->createToken('mobile-'.$platform,self::ABILITIES,$expires);
            return ['access_token'=>$new->plainTextToken,'token_type'=>'Bearer','expires_at'=>$expires->toIso8601String(),'user'=>['id'=>$user->id,'name'=>$user->name]];
        });}catch(QueryException $e){throw new ApiProblem(in_array($e->getCode(),['23000','23505'],true)?'account_conflict':'unavailable',in_array($e->getCode(),['23000','23505'],true)?409:503);}
    }
}

<?php
namespace App\Services\Web;
use App\Models\{LegalRequest, User};
final class LegalDesk
{
    public const PAGES = ['privacy','terms','about','contact','faq','report-fraud','how-we-judge','accessibility','about-the-project'];
    public const RIGHTS = ['access','copy','rectification','deletion','withdrawal','objection','restriction'];
    public const CONTACT = ['question','technical','accessibility','privacy'];

    public function accept(User $user): void
    {
        \Illuminate\Support\Facades\DB::transaction(function()use($user){
            $user->forceFill(['legal_version'=>config('legal.version'),'legal_accepted_at'=>now('Asia/Amman')->utc()])->save();
            app(ConsentLedger::class)->record($user,'account.policy',true);
        });
    }
    public function withdraw(User $user): void
    {
        $version=$user->legal_version ?: config('legal.version');
        \Illuminate\Support\Facades\DB::transaction(function()use($user,$version){
            $user->forceFill(['legal_version'=>null,'legal_accepted_at'=>null])->save();
            app(ConsentLedger::class)->record($user,'account.policy',false,$version);
        });
    }
    public function submit(?User $user, string $kind, string $category, string $locale): LegalRequest
    {
        return LegalRequest::create(['user_id'=>$user?->id,'kind'=>$kind,'category'=>$category,'locale'=>$locale,
            'due_at'=>now('Asia/Amman')->addDays(config('legal.response_days'))->utc()]);
    }
    public function setStatus(LegalRequest $ticket, string $status): void
    {
        $ticket->update(['status'=>$status,'closed_at'=>$status==='completed' ? now('Asia/Amman')->utc() : null]);
    }
    public function prune(): int
    {
        return LegalRequest::whereNotNull('closed_at')->where('closed_at','<=',now('Asia/Amman')->subDays(config('legal.closed_request_retention_days'))->utc())->delete();
    }
}

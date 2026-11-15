<?php
namespace Tests\Feature;
use App\Models\{LegalRequest,User};
use App\Services\Web\LegalDesk;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\{DB,Http};
use Carbon\Carbon;
use Tests\TestCase;

final class LegalPagesTest extends TestCase
{
 protected function setUp():void {
  parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests();
 }
 private function member(string $email='legal-user@example.test'):User {
  $u=User::create(['name'=>'Synthetic legal test','email'=>$email,'provider'=>'google']);$u->forceFill(['email_verified_at'=>now()])->save();return $u;
 }
 private function administrator():User { config(['amanlink.admin_email'=>'legal-admin@example.test']);return $this->member('legal-admin@example.test'); }
 public function test_all_pages_are_arabic_first_and_explicit_english_is_ltr():void {
  foreach(LegalDesk::PAGES as $page) {
   $this->withSession(['legal_locale'=>'ar'])->get('/'.$page)->assertOk()->assertSee('<html lang="ar" dir="rtl">',false)->assertSee(__('legal.pages.'.$page.'.title'))->assertHeader('Cache-Control','no-store, private');
   $this->get('/'.$page.'?lang=en')->assertOk()->assertSee('<html lang="en" dir="ltr">',false)->assertSee(__('legal.pages.'.$page.'.title'));
  }
  Http::assertNothingSent();
 }
 public function test_footer_is_present_on_home_private_and_error_pages():void {
  foreach(['/', '/not-a-real-page'] as $url) {
   $r=$this->get($url)->assertSee('/css/app.css',false)->assertDontSee(' style=',false);
   foreach(['privacy','terms','report-fraud','faq','accessibility','how-we-judge','about-the-project'] as $page) $r->assertSee('/'.$page.'?lang=',false);
  }
  $this->actingAs($this->member())->get('/profile')->assertOk()->assertSee('/privacy?lang=',false)->assertSee('/accessibility?lang=',false);
  $offline=file_get_contents(public_path('offline.html'));
  foreach(LegalDesk::PAGES as $page) $this->assertStringContainsString('/'.$page.'?lang=ar',$offline);
 }
 public function test_unconfirmed_identity_email_and_draft_are_explicit():void {
  $this->get('/privacy')->assertOk()->assertDontSee('legal-review',false)->assertSee('14')->assertSee('VirusTotal')->assertSee('Have I Been Pwned')->assertSee(config('legal.version'))->assertDontSee('mailto:',false);
  config(['legal.contact_email'=>'confirmed-contact@example.test']);
  $this->get('/contact')->assertOk()->assertSee('mailto:confirmed-contact@example.test',false);
 }
 public function test_first_login_checkbox_records_only_current_version_after_explicit_acceptance():void {
  $u=$this->member();
  $this->actingAs($u)->get('/profile')->assertSee('data-legal-consent',false)->assertSee('name="consent" value="1" required',false);
  $this->post('/legal/accept',['version'=>config('legal.version')])->assertSessionHasErrors('consent');
  $this->assertNull($u->fresh()->legal_accepted_at);
  $this->post('/legal/accept',['consent'=>1,'version'=>'old'])->assertSessionHasErrors('version');
  $this->post('/legal/accept',['consent'=>1,'version'=>config('legal.version'),'is_admin'=>1])->assertRedirect('/profile');
  $this->assertSame(config('legal.version'),$u->fresh()->legal_version);$this->assertNotNull($u->fresh()->legal_accepted_at);
  $this->assertFalse($u->fresh()->isAdmin());
  $this->get('/profile')->assertDontSee('data-legal-consent',false);
  config(['legal.version'=>'2026-11-15.1']);$this->get('/profile')->assertSee('data-legal-consent',false);
 }
 public function test_contact_is_category_only_and_never_stores_or_flashes_extra_raw_input():void {
  $this->get('/contact')->assertDontSee('<textarea',false)->assertDontSee('type="file"',false)->assertDontSee('name="email"',false);
  $this->post('/legal/requests/contact',['category'=>'PRIVATE_CATEGORY','consent'=>1,'message'=>'PRIVATE_RAW','email'=>'PRIVATE_EMAIL','description'=>'PRIVATE_DESCRIPTION'])->assertSessionHasErrors('category')->assertSessionMissing('_old_input.category')->assertSessionMissing('_old_input.message')->assertSessionMissing('_old_input.email')->assertSessionMissing('_old_input.description');
  $this->assertSame(0,LegalRequest::count());
  $this->post('/legal/requests/contact',['category'=>'technical','consent'=>1,'message'=>'PRIVATE_RAW'])->assertRedirect('/contact?lang=ar');
  $row=LegalRequest::firstOrFail();$this->assertSame('technical',$row->category);$this->assertNull($row->user_id);
  $this->assertStringNotContainsString('PRIVATE_RAW',json_encode(DB::table('legal_requests')->first()));Http::assertNothingSent();
 }
 public function test_rights_require_account_and_consent_and_request_views_are_private():void {
  $this->post('/legal/requests/rights',['category'=>'copy','consent'=>1])->assertForbidden();
  $u=$this->member();$other=$this->member('other@example.test');
  app(LegalDesk::class)->submit($other,'rights','objection','en');
  $this->actingAs($u)->post('/legal/requests/rights',['category'=>'copy'])->assertSessionHasErrors('consent');
  $this->post('/legal/requests/rights',['category'=>'copy','consent'=>1])->assertRedirect('/privacy?lang=ar');
  $this->get('/privacy')->assertSee(__('legal.categories.copy'))->assertDontSee('other@example.test');
  $this->get('/admin/legal')->assertForbidden();
  $this->assertSame(1,LegalRequest::where('user_id',$u->id)->count());
  $this->assertNull($u->fresh()->deletion_requested_at);
 }
 public function test_admin_queue_requires_confirmation_and_does_not_automatically_fulfill_rights():void {
  $u=$this->member();$ticket=app(LegalDesk::class)->submit($u,'rights','deletion','ar');
  $this->actingAs($this->administrator())->get('/admin/legal')->assertOk()->assertSee($u->email);
  $this->put('/admin/legal/'.$ticket->id,['status'=>'completed'])->assertSessionHasErrors('confirm');
  $this->put('/admin/legal/'.$ticket->id,['status'=>'completed','confirm'=>1])->assertRedirect('/admin/legal');
  $this->assertNotNull($ticket->fresh()->closed_at);$this->assertNull($u->fresh()->deletion_requested_at);
 }
 public function test_withdrawal_is_explicit_clears_acknowledgment_and_logs_out_without_deleting():void {
  $u=$this->member();app(LegalDesk::class)->accept($u);
  $this->actingAs($u)->post('/legal/withdraw')->assertSessionHasErrors('confirm');
  $this->post('/legal/withdraw',['confirm'=>1])->assertRedirect('/privacy?lang=ar');
  $this->assertGuest();$this->assertNull($u->fresh()->legal_version);$this->assertNull($u->fresh()->legal_accepted_at);$this->assertNull($u->fresh()->deleted_at);
 }
 public function test_amman_response_target_and_closed_request_cleanup_boundary():void {
  Carbon::setTestNow(Carbon::parse('2026-11-13 00:01:00','Asia/Amman'));
  try {
   $desk=app(LegalDesk::class);$open=$desk->submit(null,'contact','question','ar');
   $this->assertSame('2026-11-27 00:01',$open->fresh()->due_at->timezone('Asia/Amman')->format('Y-m-d H:i'));
   $old=$desk->submit(null,'contact','question','ar');$old->update(['status'=>'completed','closed_at'=>now()->subDays(90)]);
   $recent=$desk->submit(null,'contact','question','ar');$recent->update(['status'=>'completed','closed_at'=>now()->subDays(90)->addSecond()]);
   $this->assertSame(1,$desk->prune());$this->assertNotNull($open->fresh());$this->assertNotNull($recent->fresh());$this->assertNull($old->fresh());
  }finally{Carbon::setTestNow();}
 }
 public function test_report_fraud_does_not_invent_directory_channels():void {
  $this->get('/report-fraud?lang=en')->assertOk()->assertSee(__('fraud.reporting_empty'))->assertSee(__('fraud.psd_unavailable'))->assertSee('data-bank-first',false);
  Http::assertNothingSent();
 }
 public function test_translation_keys_and_section_counts_are_in_sync_and_sources_marked_for_review():void {
  $ar=require lang_path('ar/legal.php');$en=require lang_path('en/legal.php');$this->assertSame(array_keys($ar),array_keys($en));
  foreach(LegalDesk::PAGES as $page) $this->assertCount(count($ar['pages'][$page]['sections']),$en['pages'][$page]['sections']);
  foreach(['ar','en'] as $locale)$this->assertStringContainsString('TODO-LEGAL-REVIEW',file_get_contents(lang_path($locale.'/legal.php')));
 }
}

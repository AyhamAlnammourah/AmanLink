<?php
namespace Tests\Feature;
use App\Models\{Entity,User};
use App\Services\Directory\{DirectoryRecords,DirectoryMaintenance,DirectoryMatcher};
use App\Services\OfficialEntities;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\{DB,Http};
use Tests\TestCase;
class OfficialDirectoryTest extends TestCase
{
    protected function setUp():void {parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests();}
    private function admin():User {
        config(['amanlink.admin_email'=>'directory-admin@example.test']);
        $u=User::create(['name'=>'Directory Admin','email'=>'directory-admin@example.test','provider'=>'google']);
        $u->forceFill(['email_verified_at'=>now()])->save();return $u;
    }
    private function entity():Entity {
        $e=app(DirectoryRecords::class)->saveEntity(['name_ar'=>'جهة اختبار','name_en'=>'Fixture Organization','type'=>'bank','country'=>'JO','scope'=>'local','source_kind'=>'official_site','source_url'=>'https://fixture.example.org/about']);
        app(DirectoryRecords::class)->saveChild($e,'domains',['domain'=>'fixture.example.org','kind'=>'website','source_url'=>'https://fixture.example.org/about']);return $e->refresh();
    }
    public function test_seed_is_idempotent_and_five_placeholders_never_publish():void {
        app(\Database\Seeders\OfficialDirectorySeeder::class)->run();app(\Database\Seeders\OfficialDirectorySeeder::class)->run();
        $this->assertSame(5,Entity::count());$this->assertSame(0,Entity::published()->count());
        $this->assertSame([],app(OfficialEntities::class)->snapshot()['entities']);
        $this->get('/directory')->assertOk()->assertSee('No verified entries')->assertDontSee('TODO-VERIFY 01 Bank');
    }
    public function test_admin_verification_publication_filters_and_edit_invalidation():void {
        $admin=$this->admin();$entity=$this->entity();$this->actingAs($admin);
        $this->post('/admin/directory/'.$entity->id.'/verify',[])->assertSessionHasErrors();
        $this->post('/admin/directory/'.$entity->id.'/verify',['confirm_source'=>1,'confirm_public'=>1,'confirm_health'=>1])->assertRedirect();
        $this->assertSame('verified',$entity->refresh()->status);
        $this->get('/directory?q=Fixture&type=bank&country=JO')->assertOk()->assertSee('Fixture Organization')->assertSee('Last verified')->assertDontSee($admin->email);
        $this->get('/directory?type=telecom')->assertOk()->assertDontSee('Fixture Organization');
        $this->get('/directory?lang=ar')->assertOk()->assertSee('دليل جهات الاتصال الرسمية')->assertSee('dir="rtl"',false);
        $this->get('/admin/directory/'.$entity->id)->assertOk();
        app(DirectoryRecords::class)->saveChild($entity,'phones',['number'=>'+96265550123','purpose'=>'support','source_url'=>'https://fixture.example.org/contact']);
        $this->assertSame('needs_review',$entity->refresh()->status);$this->assertSame([],app(OfficialEntities::class)->snapshot()['entities']);
    }
    public function test_nonadmins_cannot_edit_and_unapproved_sources_cannot_publish():void {
        $entity=$this->entity();$member=User::create(['name'=>'Member','email'=>'member-directory@example.test']);
        $this->actingAs($member)->get('/admin/directory')->assertForbidden();
        $this->post('/admin/directory/'.$entity->id.'/verify',['confirm_source'=>1,'confirm_public'=>1,'confirm_health'=>1])->assertForbidden();
        $admin=$this->admin();$entity->source_url='https://popularity.example.net/rank';$entity->save();
        $this->actingAs($admin)->post('/admin/directory/'.$entity->id.'/verify',['confirm_source'=>1,'confirm_public'=>1,'confirm_health'=>1])->assertSessionHasErrors();
        $this->put('/admin/directory/'.$entity->id,['name_ar'=>'اختبار','name_en'=>'Fixture','type'=>'bank','country'=>'JO','scope'=>'local','source_kind'=>'official_site','source_url'=>'https://fixture.example.org/?token=PRIVATE'])->assertSessionHasErrors()->assertSessionMissing('_old_input.source_url');
    }
    public function test_reports_keep_only_categories_and_do_not_demote_verified_records():void {
        $entity=$this->entity();app(DirectoryRecords::class)->verify($entity,$this->admin());
        $this->post('/directory/'.$entity->id.'/report',['reason'=>'wrong_domain','email'=>'PRIVATE@example.test','message'=>'PRIVATE RAW MESSAGE'])->assertRedirect();
        $this->assertStringNotContainsString('PRIVATE',json_encode(DB::table('directory_error_reports')->first()));
        $this->assertSame('verified',$entity->refresh()->status);
        $this->post('/directory/'.$entity->id.'/report',['reason'=>'invalid','contact'=>'PRIVATE RAW CONTACT'])->assertSessionHasErrors('reason')->assertSessionMissing('_old_input.contact');
    }
    public function test_phone_matching_and_scanner_bridge_use_only_approved_contacts():void {
        $entity=$this->entity();app(DirectoryRecords::class)->saveChild($entity,'phones',['number'=>'+96265550123','purpose'=>'support','source_url'=>'https://fixture.example.org/contact']);
        $this->assertSame('none',app(DirectoryMatcher::class)->match_phone('+96265550123')['match']);
        app(DirectoryRecords::class)->verify($entity,$this->admin());
        $this->assertSame('exact',app(DirectoryMatcher::class)->match_phone('+٩٦٢ ٦٥٥٥٠١٢٣')['match']);
        $this->assertSame(['+96265550123'],app(OfficialEntities::class)->snapshot()['entities'][0]['official_phones']);
        Http::fake(['*'=>Http::response(['status'=>'ok','match'=>'lookalike','matches'=>[]])]);
        $this->assertSame('lookalike',app(DirectoryMatcher::class)->match_domain('f1xture.example.org')['match']);
    }
    public function test_monthly_probe_flags_changes_without_deleting_or_renewing_verification():void {
        $entity=$this->entity();$admin=$this->admin();app(DirectoryRecords::class)->verify($entity,$admin);$stamp=$entity->verified_at->toIso8601String();
        $changed=false;
        Http::fake(function() use (&$changed) { return Http::response($changed ? ['status'=>'review','reason'=>'redirect_changed','hosts'=>['fixture.example.org'],'http_status'=>302] : ['status'=>'ok','reason'=>'resolved','hosts'=>['fixture.example.org'],'http_status'=>200]); });
        $this->assertSame(0,app(DirectoryMaintenance::class)->run()['review']);
        $changed=true;
        $this->assertSame(1,app(DirectoryMaintenance::class)->run()['review']);
        $this->assertSame(1,$entity->domains()->count());$this->assertSame('needs_review',$entity->refresh()->status);
        $this->assertSame($stamp,$entity->verified_at->toIso8601String());
        $this->actingAs($admin)->get('/admin/directory/'.$entity->id)->assertOk()->assertSee('Maintenance evidence');
    }
    public function test_admin_crud_deletes_only_with_confirmation():void {
        $admin=$this->admin();$entity=$this->entity();$this->actingAs($admin);
        $this->get('/admin/directory/create')->assertOk();$this->get('/admin/directory')->assertOk();
        $row=$entity->domains()->first();
        $this->delete('/admin/directory/'.$entity->id.'/records/domains/'.$row->id,[])->assertSessionHasErrors();
        $this->delete('/admin/directory/'.$entity->id.'/records/domains/'.$row->id,['confirm'=>1])->assertRedirect();
        $this->assertSame(0,$entity->domains()->count());
        $this->delete('/admin/directory/'.$entity->id,['confirm'=>1])->assertRedirect();$this->assertNull(Entity::find($entity->id));
    }
}

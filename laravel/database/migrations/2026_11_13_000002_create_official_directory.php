<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
return new class extends Migration {
    public function up(): void
    {
        Schema::create('entities', function (Blueprint $t) {
            $t->id(); $t->string('seed_key', 80)->nullable()->unique();
            $t->string('name_ar', 100); $t->string('name_en', 100);
            $t->enum('type', ['bank','telecom','delivery','government','payment','ecommerce','other']);
            $t->string('country', 2); $t->enum('scope', ['local','global']);
            $t->enum('status', ['todo_verify','draft','verified','needs_review','retired'])->default('draft');
            $t->string('source_url', 1000)->nullable(); $t->string('source_kind', 30)->default('official_site');
            $t->timestamp('verified_at')->nullable(); $t->foreignId('verified_by')->nullable()->constrained('users')->nullOnDelete();
            $t->timestamps(); $t->index(['status','type','country']);
        });
        foreach (['entity_domains','entity_phones','entity_reporting_channels','entity_notes'] as $name) {
            Schema::create($name, function (Blueprint $t) use ($name) {
                $t->id(); $t->foreignId('entity_id')->constrained('entities')->cascadeOnDelete();
                if ($name === 'entity_domains') {
                    $t->string('domain', 253); $t->enum('kind', ['website','app','email','short']);
                    $t->boolean('allow_health_checks')->default(false); $t->timestamp('checked_at')->nullable();
                    $t->string('check_status', 32)->nullable(); $t->json('check_metadata')->nullable();
                    $t->string('baseline_sha256',64)->nullable(); $t->unique(['entity_id','domain']);
                } elseif ($name === 'entity_phones') {
                    $t->string('number', 20); $t->string('purpose', 100); $t->unique(['entity_id','number']);
                } elseif ($name === 'entity_reporting_channels') {
                    $t->enum('kind', ['website','email','phone']); $t->string('value', 1000);
                } else { $t->text('note_ar'); $t->text('note_en'); }
                $t->string('source_url', 1000); $t->timestamp('verified_at')->nullable();
                $t->foreignId('verified_by')->nullable()->constrained('users')->nullOnDelete();
                $t->enum('status', ['draft','verified','needs_review'])->default('draft'); $t->timestamps();
            });
        }
        Schema::create('directory_error_reports', function (Blueprint $t) {
            $t->id(); $t->foreignId('entity_id')->constrained('entities')->cascadeOnDelete();
            $t->string('reason',32); $t->string('status',16)->default('open'); $t->timestamp('reported_at');
        });
    }
    public function down(): void
    {
        foreach (['directory_error_reports','entity_notes','entity_reporting_channels','entity_phones','entity_domains','entities'] as $name) Schema::dropIfExists($name);
    }
};

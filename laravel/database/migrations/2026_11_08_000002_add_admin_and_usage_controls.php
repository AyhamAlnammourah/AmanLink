<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration {
    public function up(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->unsignedInteger('scan_credits')->default(100);
            $table->unsignedInteger('daily_scan_limit')->default(50);
            $table->boolean('is_suspended')->default(false);
        });
        Schema::create('service_credentials', function (Blueprint $table) {
            $table->id();
            $table->string('provider')->unique();
            $table->text('secret')->nullable();
            $table->boolean('enabled')->default(true);
            $table->foreignId('updated_by')->nullable()->constrained('users')->nullOnDelete();
            $table->timestamps();
        });
        Schema::create('scan_usages', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->constrained()->cascadeOnDelete();
            $table->string('status', 16)->default('reserved');
            $table->string('scan_type', 32);
            $table->timestamps();
            $table->index(['user_id', 'created_at', 'status']);
        });
        Schema::create('admin_events', function (Blueprint $table) {
            $table->id();
            $table->foreignId('actor_id')->constrained('users')->cascadeOnDelete();
            $table->string('action');
            $table->string('target');
            $table->json('metadata')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('admin_events');
        Schema::dropIfExists('scan_usages');
        Schema::dropIfExists('service_credentials');
        Schema::table('users', fn (Blueprint $table) => $table->dropColumn(['scan_credits', 'daily_scan_limit', 'is_suspended']));
    }
};

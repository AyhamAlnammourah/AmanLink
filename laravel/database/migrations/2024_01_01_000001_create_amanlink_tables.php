<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration {
    public function up(): void
    {
        // --- Users table ---
        Schema::create('users', function (Blueprint $table) {
            $table->id();
            $table->string('name');
            $table->string('email')->unique();
            $table->string('provider')->nullable();       // google, facebook
            $table->string('provider_id')->nullable();
            $table->string('avatar')->nullable();
            $table->timestamp('email_verified_at')->nullable();
            $table->rememberToken();
            $table->timestamps();
        });

        // --- Sessions table (for database session driver) ---
        Schema::create('sessions', function (Blueprint $table) {
            $table->string('id')->primary();
            $table->foreignId('user_id')->nullable()->index();
            $table->string('ip_address', 45)->nullable();
            $table->text('user_agent')->nullable();
            $table->longText('payload');
            $table->integer('last_activity')->index();
        });

        // --- Scan Results table ---
        // Stores ONLY metadata — never raw files, messages, or emails
        Schema::create('scan_results', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->constrained()->cascadeOnDelete();
            $table->enum('scan_type', ['link', 'file', 'sms', 'qr', 'domain', 'email', 'breach']);
            $table->enum('threat_level', ['potential_threat', 'use_caution', 'no_warning']);
            $table->text('summary');
            $table->json('details')->nullable();  // Safe metadata only
            $table->timestamps();

            $table->index(['user_id', 'created_at']);
            $table->index('scan_type');
            $table->index('threat_level');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('scan_results');
        Schema::dropIfExists('sessions');
        Schema::dropIfExists('users');
    }
};

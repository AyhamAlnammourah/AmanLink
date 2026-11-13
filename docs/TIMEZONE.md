# Amman calendar days / الأيام حسب توقيت عمّان

The user-facing calendar zone is the IANA name Asia/Amman, configured by
amanlink.quota_timezone. Daily scan limits, history date filters, CSV timestamps,
administrative totals and displayed dates use that zone.

منطقة التقويم المعروضة للمستخدم هي Asia/Amman. تُحسب حدود الفحص اليومية
وفلاتر السجل والتواريخ المعروضة والتصدير حسب توقيت عمّان.

SQLite timestamps and the Laravel application clock use UTC for storage and
compatibility with existing records. Convert local midnight to UTC when querying
those records. Calculate the next midnight by adding a local calendar day, never
by applying a fixed offset or assuming every day lasts 24 hours.

تعتمد الاستعلامات على تحويل منتصف الليل المحلي إلى UTC، مع الحفاظ على
السجلات المخزّنة. لا يُستخدم فرق ساعات ثابت.

Basis: the existing UTC timestamp storage and Carbon timezone-aware calendar
operations, backed by the installed IANA timezone database. Tests cover a current
date and a historical winter date so historical timezone rules are exercised.
Limits: future civil-time changes require updated PHP/browser timezone data.
Engine provenance and machine-readable evidence timestamps retain their explicit
UTC/ISO representation; user-facing dates are converted at presentation time.

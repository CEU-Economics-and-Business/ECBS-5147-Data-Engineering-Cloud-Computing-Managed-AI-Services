# Grader for Homework 4 (`serverless/ASSIGNMENT.md`)

Static checks on the cloned repository plus AWS lookups (CloudTrail event history, IAM access
keys). Student code is never executed. Needs the admin profile:

```
AWS_PROFILE=ceu ./grade.py --repo https://github.com/org/repo \
    --aws-user a@student.ceu.edu --aws-user b@student.ceu.edu --app-password '...'
AWS_PROFILE=ceu ./grade.py --batch submissions.csv   # name,repo,aws_users,app_password (users ';'-separated)
```

Reports go to `reports/<name>.md` (gitignored). Items marked *heuristic* and the "no login"
penalty need a TA to confirm on the live app. CloudTrail event history only goes back 90 days,
so grade before mid-March 2027, and before students delete their app keys (D2).

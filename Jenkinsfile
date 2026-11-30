pipeline {
    agent any

    environment {
        IMAGE_NAME = 'appsegura-ev3'
        ZAP_IMAGE  = 'zaproxy/zap-stable'
    }

    stages {
        stage('Build') {
            steps {
                echo '=== BUILD: compilación y construcción de imagen ==='
                sh 'python3 -m py_compile app.py app_vulnerable.py'
                sh 'docker build -t appsegura-ev3 .'
            }
        }

        stage('Test') {
            steps {
                echo '=== TEST: pruebas unitarias y de seguridad ==='
                sh 'python3 -m pytest -q tests/test_security.py'
            }
        }

        stage('Security Scan') {
            steps {
                echo '=== SECURITY: Bandit (SAST) ==='
                sh 'bandit -r . -x app_vulnerable.py -f txt || true'
                echo '=== SECURITY: pip-audit (SCA) ==='
                sh 'pip-audit -r requirements.txt || true'
            }
        }

        stage('OWASP ZAP') {
            steps {
                echo '=== DAST: OWASP ZAP baseline ==='
                sh 'docker run --rm --network host -v "$WORKSPACE/zap-report:/zap/wrk:rw" zaproxy/zap-stable zap-baseline.py -t http://127.0.0.1:5002 -g gen.conf -r zap_report.html -J zap_report.json || true'
                archiveArtifacts artifacts: 'zap-report/*', allowEmptyArchive: true
            }
        }

        stage('Deploy') {
            steps {
                echo '=== DEPLOY: aplicación corregida ==='
                sh 'docker rm -f appsegura-ev3 || true'
                sh 'docker run -d --name appsegura-ev3 -p 5002:5000 -e APP_HOST=0.0.0.0 appsegura-ev3'
                sh 'sleep 5 && curl -s http://localhost:5002/'
            }
        }
    }

    post {
        always {
            echo 'EV3 pipeline finalizado'
        }
    }
}

@echo off
chcp 65001 >nul
REM ---- Squad Up: JUnit 5 tests + JaCoCo code coverage (only Java is needed, no Maven) ----
cd /d "%~dp0"

where javac >nul 2>nul
if errorlevel 1 (
    echo ERROR: javac not found. A JDK must be installed and on PATH.
    pause
    exit /b 1
)

if not exist lib mkdir lib
if not exist lib\junit-console.jar (
    echo Downloading JUnit 5 ...
    curl.exe -L -o lib\junit-console.jar https://repo1.maven.org/maven2/org/junit/platform/junit-platform-console-standalone/1.10.2/junit-platform-console-standalone-1.10.2.jar
)
if not exist lib\jacocoagent.jar (
    echo Downloading JaCoCo agent ...
    curl.exe -L -o lib\jacocoagent.jar https://repo1.maven.org/maven2/org/jacoco/org.jacoco.agent/0.8.12/org.jacoco.agent-0.8.12-runtime.jar
)
if not exist lib\jacococli.jar (
    echo Downloading JaCoCo CLI ...
    curl.exe -L -o lib\jacococli.jar https://repo1.maven.org/maven2/org/jacoco/org.jacoco.cli/0.8.12/org.jacoco.cli-0.8.12-nodeps.jar
)

if exist target rmdir /s /q target
mkdir target\classes
mkdir target\test-classes

echo.
echo ===== Step 1: Compiling Java code =====
javac -d target\classes src\main\java\squadup\SquadUpBusinessLogic.java
if errorlevel 1 goto compile_error
javac -d target\test-classes -cp "target\classes;lib\junit-console.jar" src\test\java\squadup\SquadUpBusinessLogicTest.java
if errorlevel 1 goto compile_error

echo.
echo ===== Step 2: Running JUnit 5 tests (with JaCoCo agent) =====
java -Dstdout.encoding=UTF-8 -javaagent:lib\jacocoagent.jar=destfile=target\jacoco.exec -jar lib\junit-console.jar execute --class-path "target\classes;target\test-classes" --select-class squadup.SquadUpBusinessLogicTest --details=tree

echo.
echo ===== Step 3: Creating JaCoCo coverage report =====
java -jar lib\jacococli.jar report target\jacoco.exec --classfiles target\classes --sourcefiles src\main\java --html target\jacoco-report --name "Squad Up Business Logic"
echo.
echo Report: target\jacoco-report\index.html
start "" "target\jacoco-report\index.html"
pause
exit /b 0

:compile_error
echo.
echo ERROR: Compilation failed. See the message above.
pause
exit /b 1

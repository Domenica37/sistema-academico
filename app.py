import os
from flask import Flask, render_template, request, redirect, url_for, flash, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cambia-esta-clave-en-produccion")


def evaluar_estudiante(nombre, apellido, medio_ciclo, fin_ciclo, asistencia, recuperacion=None):
    """Aplica las reglas académicas indicadas en el enunciado."""
    promedio = (medio_ciclo + fin_ciclo) / 2

    if asistencia < 75:
        estado = "Reprobado por faltas"
        detalle = "La asistencia es inferior al 75 %."
        nota_final = promedio
    elif promedio < 4:
        estado = "Reprobado por notas"
        detalle = "El promedio es inferior a 4/10."
        nota_final = promedio
    elif promedio >= 7:
        estado = "Aprobado"
        detalle = "Alcanza el promedio mínimo de aprobación."
        nota_final = promedio
    else:
        if recuperacion is None:
            return {
                "requiere_recuperacion": True,
                "promedio": round(promedio, 2)
            }

        nota_final = recuperacion
        if recuperacion >= 7:
            estado = "Aprobado por recuperación"
            detalle = "La nota de recuperación es igual o superior a 7/10."
        else:
            estado = "Reprobado por recuperación"
            detalle = "La nota de recuperación es inferior a 7/10."

    return {
        "requiere_recuperacion": False,
        "nombre": nombre,
        "apellido": apellido,
        "medio_ciclo": round(medio_ciclo, 2),
        "fin_ciclo": round(fin_ciclo, 2),
        "promedio": round(promedio, 2),
        "asistencia": round(asistencia, 2),
        "recuperacion": round(recuperacion, 2) if recuperacion is not None else None,
        "nota_final": round(nota_final, 2),
        "estado": estado,
        "detalle": detalle,
    }


@app.get("/")
def index():
    estudiantes = session.get("estudiantes", [])
    total = len(estudiantes)
    aprobados = sum(1 for e in estudiantes if e["estado"].startswith("Aprobado"))
    reprobados = total - aprobados
    return render_template(
        "index.html",
        estudiantes=estudiantes,
        total=total,
        aprobados=aprobados,
        reprobados=reprobados,
    )


@app.post("/agregar")
def agregar():
    nombre = request.form.get("nombre", "").strip()
    apellido = request.form.get("apellido", "").strip()

    try:
        medio = float(request.form.get("medio_ciclo", ""))
        fin = float(request.form.get("fin_ciclo", ""))
        asistencia = float(request.form.get("asistencia", ""))
        recuperacion_texto = request.form.get("recuperacion", "").strip()
        recuperacion = float(recuperacion_texto) if recuperacion_texto else None
    except ValueError:
        flash("Ingresa valores numéricos válidos en las notas y la asistencia.", "error")
        return redirect(url_for("index"))

    if not nombre or not apellido:
        flash("Completa el nombre y el apellido del estudiante.", "error")
        return redirect(url_for("index"))

    if not (0 <= medio <= 10 and 0 <= fin <= 10):
        flash("Las notas de medio ciclo y fin de ciclo deben estar entre 0 y 10.", "error")
        return redirect(url_for("index"))

    if not 0 <= asistencia <= 100:
        flash("La asistencia debe estar entre 0 y 100.", "error")
        return redirect(url_for("index"))

    promedio = (medio + fin) / 2
    necesita_recuperacion = asistencia >= 75 and 4 <= promedio < 7
    if necesita_recuperacion and recuperacion is None:
        flash("Este estudiante necesita una nota de recuperación para determinar el resultado.", "error")
        return redirect(url_for("index"))

    if recuperacion is not None and not 0 <= recuperacion <= 10:
        flash("La nota de recuperación debe estar entre 0 y 10.", "error")
        return redirect(url_for("index"))

    if recuperacion is not None and not necesita_recuperacion:
        flash("Solo ingresa recuperación cuando el promedio está entre 4 y menos de 7 y la asistencia es al menos 75 %.", "error")
        return redirect(url_for("index"))

    resultado = evaluar_estudiante(
        nombre, apellido, medio, fin, asistencia, recuperacion
    )

    if resultado["requiere_recuperacion"]:
        flash("No se pudo determinar el resultado. Revisa la nota de recuperación.", "error")
        return redirect(url_for("index"))

    estudiantes = session.get("estudiantes", [])
    estudiantes.append(resultado)
    session["estudiantes"] = estudiantes
    session.modified = True
    flash(f"Se agregó correctamente a {nombre} {apellido}.", "success")
    return redirect(url_for("index"))


@app.post("/limpiar")
def limpiar():
    session.pop("estudiantes", None)
    flash("Se limpió la lista de estudiantes de esta sesión.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)

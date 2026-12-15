package com.bingo.servidor.ui;

import com.bingo.comun.modelo.Usuario;
import com.bingo.servidor.bd.UsuarioDAO;
import com.bingo.servidor.red.ServidorTCP;
import javafx.beans.property.SimpleStringProperty;
import javafx.collections.FXCollections;
import javafx.collections.ObservableList;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.control.*;
import javafx.scene.layout.*;

import java.util.HashSet;
import java.util.Set;

/**
 * Pestaña de administración de usuarios y saldos (CRUD SQLite + abonos/cobros en vivo).
 */
public class PanelUsuariosView extends HBox {

    private final ServidorTCP servidorTCP;
    private final UsuarioDAO usuarioDAO;

    private final ObservableList<Usuario> usuarios = FXCollections.observableArrayList();
    private final TableView<Usuario> tabla = new TableView<>(usuarios);

    // Gestión de saldos
    private final Label lblUsuarioSaldo = new Label("Seleccione un usuario de la tabla");
    private final TextField txtMontoSaldo = new TextField("50.00");

    // Formulario CRUD
    private final TextField txtId = new TextField();
    private final TextField txtNombre = new TextField();
    private final TextField txtTelefono = new TextField();
    private final PasswordField txtPassword = new PasswordField();
    private final TextField txtSaldo = new TextField("100.00");
    private final CheckBox chkAdmin = new CheckBox("Superusuario (Administrador)");
    private final Label lblFeedback = new Label();

    private Set<String> idsConectados = new HashSet<>();

    public PanelUsuariosView(ServidorTCP servidorTCP) {
        this.servidorTCP = servidorTCP;
        this.usuarioDAO = servidorTCP.getUsuarioDAO();

        setSpacing(16);
        setPadding(new Insets(16));

        VBox panelTabla = crearPanelTabla();
        HBox.setHgrow(panelTabla, Priority.ALWAYS);

        VBox railFormularios = new VBox(14, crearPanelSaldos(), crearPanelFormulario());
        railFormularios.setPrefWidth(360);
        railFormularios.setMinWidth(330);
        railFormularios.setMaxWidth(390);

        ScrollPane scrollRail = new ScrollPane(railFormularios);
        scrollRail.setFitToWidth(true);
        scrollRail.setHbarPolicy(ScrollPane.ScrollBarPolicy.NEVER);
        scrollRail.setMinWidth(350);
        scrollRail.setPrefWidth(375);

        getChildren().addAll(panelTabla, scrollRail);
        refrescarTabla();
    }

    private VBox crearPanelTabla() {
        VBox box = new VBox(10);
        box.getStyleClass().add("card");

        Label titulo = new Label("Usuarios Registrados (SQLite)");
        titulo.getStyleClass().add("section-title");

        Button btnRefrescar = new Button("Refrescar");
        btnRefrescar.getStyleClass().add("btn-ghost");
        btnRefrescar.setOnAction(e -> refrescarTabla());

        HBox top = new HBox(10, titulo, btnRefrescar);
        top.setAlignment(Pos.CENTER_LEFT);
        HBox.setHgrow(titulo, Priority.ALWAYS);
        titulo.setMaxWidth(Double.MAX_VALUE);

        TableColumn<Usuario, String> colId = new TableColumn<>("ID");
        colId.setCellValueFactory(d -> new SimpleStringProperty(d.getValue().getId()));
        colId.setPrefWidth(110);

        TableColumn<Usuario, String> colNombre = new TableColumn<>("Nombre");
        colNombre.setCellValueFactory(d -> new SimpleStringProperty(d.getValue().getNombre()));
        colNombre.setPrefWidth(170);

        TableColumn<Usuario, String> colTelefono = new TableColumn<>("Teléfono");
        colTelefono.setCellValueFactory(d -> new SimpleStringProperty(
                d.getValue().getTelefono() != null ? d.getValue().getTelefono() : "-"));
        colTelefono.setPrefWidth(125);

        TableColumn<Usuario, String> colSaldo = new TableColumn<>("Saldo ($)");
        colSaldo.setCellValueFactory(d -> new SimpleStringProperty(String.format("$%.2f", d.getValue().getSaldo())));
        colSaldo.setPrefWidth(100);

        TableColumn<Usuario, String> colRol = new TableColumn<>("Rol");
        colRol.setCellValueFactory(d -> new SimpleStringProperty(d.getValue().isEsAdmin() ? "Admin" : "Jugador"));
        colRol.setPrefWidth(90);

        TableColumn<Usuario, String> colEstado = new TableColumn<>("Estado");
        colEstado.setCellValueFactory(d -> new SimpleStringProperty(
                idsConectados.contains(d.getValue().getId()) ? "● En línea" : "Desconectado"));
        colEstado.setPrefWidth(115);

        tabla.getColumns().setAll(colId, colNombre, colTelefono, colSaldo, colRol, colEstado);
        tabla.setColumnResizePolicy(TableView.CONSTRAINED_RESIZE_POLICY_FLEX_LAST_COLUMN);
        tabla.setPlaceholder(new Label("No hay usuarios registrados"));
        VBox.setVgrow(tabla, Priority.ALWAYS);

        tabla.getSelectionModel().selectedItemProperty().addListener((obs, oldSel, sel) -> {
            if (sel != null) {
                cargarEnFormulario(sel);
            }
        });

        box.getChildren().addAll(top, tabla);
        return box;
    }

    private VBox crearPanelSaldos() {
        VBox card = new VBox(10);
        card.getStyleClass().add("card");

        Label titulo = new Label("Gestión de Saldos (Cobrar / Pagar)");
        titulo.getStyleClass().add("section-title");
        lblUsuarioSaldo.getStyleClass().add("muted-label");

        Label lblMonto = new Label("Monto ($)");
        lblMonto.getStyleClass().add("field-label");
        txtMontoSaldo.setPromptText("Ej. 50.00");

        Button btnAbonar = new Button("Abonar / Pagar (+)");
        btnAbonar.getStyleClass().add("btn-success");
        btnAbonar.setMaxWidth(Double.MAX_VALUE);
        btnAbonar.setOnAction(e -> ajustarSaldoSeleccionado(true));

        Button btnCobrar = new Button("Cobrar / Descontar (-)");
        btnCobrar.getStyleClass().add("btn-danger");
        btnCobrar.setMaxWidth(Double.MAX_VALUE);
        btnCobrar.setOnAction(e -> ajustarSaldoSeleccionado(false));

        HBox botones = new HBox(8, btnAbonar, btnCobrar);
        HBox.setHgrow(btnAbonar, Priority.ALWAYS);
        HBox.setHgrow(btnCobrar, Priority.ALWAYS);

        card.getChildren().addAll(titulo, lblUsuarioSaldo, lblMonto, txtMontoSaldo, botones);
        return card;
    }

    private VBox crearPanelFormulario() {
        VBox card = new VBox(8);
        card.getStyleClass().add("card");

        Label titulo = new Label("Formulario de Usuario");
        titulo.getStyleClass().add("section-title");

        txtId.setPromptText("Ej. jugador01");
        txtNombre.setPromptText("Nombre completo");
        txtTelefono.setPromptText("0414-0000000");
        txtPassword.setPromptText("Contraseña (opcional al actualizar)");
        txtSaldo.setPromptText("100.00");

        Button btnCrear = new Button("Crear");
        btnCrear.getStyleClass().add("btn-primary");
        btnCrear.setMaxWidth(Double.MAX_VALUE);
        btnCrear.setOnAction(e -> crearUsuario());

        Button btnActualizar = new Button("Actualizar");
        btnActualizar.setMaxWidth(Double.MAX_VALUE);
        btnActualizar.setOnAction(e -> actualizarUsuario());

        Button btnEliminar = new Button("Eliminar");
        btnEliminar.getStyleClass().add("btn-danger");
        btnEliminar.setMaxWidth(Double.MAX_VALUE);
        btnEliminar.setOnAction(e -> eliminarUsuario());

        Button btnLimpiar = new Button("Limpiar");
        btnLimpiar.getStyleClass().add("btn-ghost");
        btnLimpiar.setMaxWidth(Double.MAX_VALUE);
        btnLimpiar.setOnAction(e -> limpiarFormulario());

        HBox fila1 = new HBox(8, btnCrear, btnActualizar);
        HBox.setHgrow(btnCrear, Priority.ALWAYS);
        HBox.setHgrow(btnActualizar, Priority.ALWAYS);

        HBox fila2 = new HBox(8, btnEliminar, btnLimpiar);
        HBox.setHgrow(btnEliminar, Priority.ALWAYS);
        HBox.setHgrow(btnLimpiar, Priority.ALWAYS);

        lblFeedback.setWrapText(true);
        lblFeedback.getStyleClass().add("muted-label");

        card.getChildren().addAll(
                titulo,
                etiquetaCampo("ID de Usuario"), txtId,
                etiquetaCampo("Nombre"), txtNombre,
                etiquetaCampo("Teléfono"), txtTelefono,
                etiquetaCampo("Contraseña"), txtPassword,
                etiquetaCampo("Saldo Inicial / Actual ($)"), txtSaldo,
                chkAdmin,
                fila1, fila2, lblFeedback
        );
        return card;
    }

    private Label etiquetaCampo(String texto) {
        Label l = new Label(texto);
        l.getStyleClass().add("field-label");
        return l;
    }

    private void cargarEnFormulario(Usuario u) {
        txtId.setText(u.getId());
        txtNombre.setText(u.getNombre());
        txtTelefono.setText(u.getTelefono() != null ? u.getTelefono() : "");
        txtPassword.clear();
        txtSaldo.setText(String.format("%.2f", u.getSaldo()));
        chkAdmin.setSelected(u.isEsAdmin());
        lblUsuarioSaldo.setText("Seleccionado: " + u.getNombre() + " (" + u.getId() + ") | Saldo: $" + String.format("%.2f", u.getSaldo()));
    }

    private void limpiarFormulario() {
        tabla.getSelectionModel().clearSelection();
        txtId.clear();
        txtNombre.clear();
        txtTelefono.clear();
        txtPassword.clear();
        txtSaldo.setText("100.00");
        chkAdmin.setSelected(false);
        lblUsuarioSaldo.setText("Seleccione un usuario de la tabla");
        mostrarFeedback("", false);
    }

    private void ajustarSaldoSeleccionado(boolean abonar) {
        Usuario sel = tabla.getSelectionModel().getSelectedItem();
        if (sel == null) {
            mostrarFeedback("Seleccione un usuario de la tabla para ajustar su saldo.", true);
            return;
        }
        double monto;
        try {
            monto = Double.parseDouble(txtMontoSaldo.getText().trim().replace(",", "."));
            if (monto <= 0) {
                mostrarFeedback("El monto debe ser mayor a $0.", true);
                return;
            }
        } catch (NumberFormatException ex) {
            mostrarFeedback("Ingrese un monto numérico válido.", true);
            return;
        }

        double delta = abonar ? monto : -monto;
        if (usuarioDAO.ajustarSaldo(sel.getId(), delta)) {
            Usuario actualizado = usuarioDAO.obtenerPorId(sel.getId());
            if (actualizado != null) {
                servidorTCP.notificarSaldoUsuario(actualizado.getId(), actualizado.getSaldo());
                refrescarTabla();
                seleccionarPorId(actualizado.getId());
                mostrarFeedback((abonar ? "Abonado $" : "Cobrado $") + String.format("%.2f", monto)
                        + " a " + actualizado.getId() + ". Nuevo saldo: $" + String.format("%.2f", actualizado.getSaldo()), false);
            }
        } else {
            mostrarFeedback("No se pudo ajustar el saldo (verifique que el usuario tenga fondos suficientes).", true);
        }
    }

    private void crearUsuario() {
        String id = txtId.getText().trim();
        String nombre = txtNombre.getText().trim();
        String telefono = txtTelefono.getText().trim();
        String pass = txtPassword.getText();
        if (id.isEmpty() || nombre.isEmpty() || pass.isEmpty()) {
            mostrarFeedback("ID, nombre y contraseña son obligatorios para crear un usuario.", true);
            return;
        }
        double saldo = parsearSaldo();
        if (Double.isNaN(saldo) || saldo < 0) {
            mostrarFeedback("Ingrese un saldo válido (>= 0).", true);
            return;
        }

        Usuario nuevo = new Usuario(id, nombre, telefono, saldo, chkAdmin.isSelected());
        if (usuarioDAO.registrarUsuario(nuevo, pass)) {
            refrescarTabla();
            seleccionarPorId(id);
            txtPassword.clear();
            mostrarFeedback("Usuario '" + id + "' creado correctamente.", false);
        } else {
            mostrarFeedback("No se pudo crear el usuario (es posible que el ID ya exista).", true);
        }
    }

    private void actualizarUsuario() {
        String id = txtId.getText().trim();
        String nombre = txtNombre.getText().trim();
        String telefono = txtTelefono.getText().trim();
        if (id.isEmpty() || nombre.isEmpty()) {
            mostrarFeedback("ID y nombre son obligatorios para actualizar.", true);
            return;
        }
        double saldo = parsearSaldo();
        if (Double.isNaN(saldo) || saldo < 0) {
            mostrarFeedback("Ingrese un saldo válido (>= 0).", true);
            return;
        }

        Usuario editado = new Usuario(id, nombre, telefono, saldo, chkAdmin.isSelected());
        if (usuarioDAO.actualizarUsuario(editado)) {
            String nuevaPass = txtPassword.getText();
            if (nuevaPass != null && !nuevaPass.isBlank()) {
                usuarioDAO.actualizarPassword(id, nuevaPass);
                txtPassword.clear();
            }
            servidorTCP.notificarSaldoUsuario(id, saldo);
            refrescarTabla();
            seleccionarPorId(id);
            mostrarFeedback("Usuario '" + id + "' actualizado.", false);
        } else {
            mostrarFeedback("No se encontró el usuario '" + id + "' para actualizar.", true);
        }
    }

    private void eliminarUsuario() {
        String id = txtId.getText().trim();
        if (id.isEmpty()) {
            mostrarFeedback("Seleccione o escriba el ID del usuario a eliminar.", true);
            return;
        }
        if ("admin".equalsIgnoreCase(id)) {
            mostrarFeedback("No se puede eliminar la cuenta principal 'admin'.", true);
            return;
        }
        if (usuarioDAO.eliminarUsuario(id)) {
            limpiarFormulario();
            refrescarTabla();
            mostrarFeedback("Usuario '" + id + "' eliminado de la base de datos.", false);
        } else {
            mostrarFeedback("No se pudo eliminar el usuario '" + id + "'.", true);
        }
    }

    private double parsearSaldo() {
        try {
            return Double.parseDouble(txtSaldo.getText().trim().replace(",", "."));
        } catch (NumberFormatException e) {
            return Double.NaN;
        }
    }

    private void seleccionarPorId(String id) {
        for (Usuario u : usuarios) {
            if (u.getId().equals(id)) {
                tabla.getSelectionModel().select(u);
                cargarEnFormulario(u);
                break;
            }
        }
    }

    private void mostrarFeedback(String texto, boolean esError) {
        lblFeedback.setText(texto);
        lblFeedback.getStyleClass().removeAll("muted-label", "error-label", "success-label");
        lblFeedback.getStyleClass().add(esError ? "error-label" : "success-label");
    }

    public void refrescarTabla() {
        String idSeleccionado = tabla.getSelectionModel().getSelectedItem() != null
                ? tabla.getSelectionModel().getSelectedItem().getId()
                : null;

        idsConectados = new HashSet<>();
        for (Usuario u : servidorTCP.getUsuariosConectados()) {
            idsConectados.add(u.getId());
        }

        usuarios.setAll(usuarioDAO.listarUsuarios());
        tabla.refresh();

        if (idSeleccionado != null) {
            for (Usuario u : usuarios) {
                if (u.getId().equals(idSeleccionado)) {
                    tabla.getSelectionModel().select(u);
                    lblUsuarioSaldo.setText("Seleccionado: " + u.getNombre() + " (" + u.getId() + ") | Saldo: $" + String.format("%.2f", u.getSaldo()));
                    break;
                }
            }
        }
    }
}

"""Formularios del catálogo y de la selección de productos del menú."""

from django import forms

from .models import Menu, Producto


class ProductoForm(forms.ModelForm):
    """Valida precio, categoría y nombre antes de guardar el producto."""

    class Meta:
        model = Producto
        fields = ['nombre', 'descripcion', 'precio', 'categoria', 'imagen']
        labels = {'descripcion': 'Descripción', 'categoria': 'Categoría'}
        help_texts = {
            'imagen': 'Ruta desde static, por ejemplo images/ensalada.jpg.',
        }
        widgets = {'descripcion': forms.Textarea(attrs={'rows': 3})}

    def clean(self) -> dict:
        """Impide repetir un nombre en la misma categoría al crear o editar."""
        datos = super().clean()
        nombre = datos.get('nombre')
        categoria = datos.get('categoria')
        if nombre and categoria:
            duplicados = Producto.objects.filter(
                nombre__iexact=nombre, categoria=categoria,
            )
            if duplicados.exclude(pk=self.instance.pk).exists():
                self.add_error(
                    'nombre',
                    'Ya existe un producto con ese nombre en esta categoría.',
                )
        return datos


class MenuForm(forms.ModelForm):
    """Solicita una fecha y al menos un producto activo del catálogo."""

    fecha = forms.DateField(
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
    )
    productos = forms.ModelMultipleChoiceField(
        queryset=Producto.objects.filter(activo=True).order_by('nombre'),
        widget=forms.CheckboxSelectMultiple,
        error_messages={
            'required': 'Selecciona al menos un producto.',
            'invalid_choice': (
                'Todos los productos seleccionados deben estar disponibles.'
            ),
            'invalid_pk_value': (
                'Selecciona productos disponibles de la lista.'
            ),
        },
    )

    class Meta:
        model = Menu
        fields = ['fecha', 'productos']

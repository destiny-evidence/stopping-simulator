Installation
============

buscarpy needs Python 3.11 or later.
In a project managed with `uv <https://docs.astral.sh/uv/>`_, add it with

.. code-block:: console

   $ uv add buscarpy

and in any other virtual environment, install it with pip:

.. code-block:: console

   (.venv) $ pip install buscarpy

The plotting functions in ``buscarpy.plotting`` need matplotlib,
which the ``plot`` extra installs:

.. code-block:: console

   $ uv add "buscarpy[plot]"
   (.venv) $ pip install "buscarpy[plot]"

The quotes stop shells such as zsh from reading the square brackets as a pattern.

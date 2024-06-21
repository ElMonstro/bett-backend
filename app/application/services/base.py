import abc


class IService(metaclass=abc.ABCMeta):
    """Defines a generic interface for application services.

    This interface specifies the contract for application services that encapsulate
    application logic and domain logic interaction, guiding the implementation of
    services that perform specific business operations or actions.

    Implementing classes should provide concrete behaviors aligned with a business
    capability or operation, detailing the execution of application and domain logic.
    """

    @abc.abstractmethod
    def process(self):
        """Executes the service's main logic.

        This abstract method should be implemented by subclasses to define the specific
        operations or actions constituting the service's logic.
        """
